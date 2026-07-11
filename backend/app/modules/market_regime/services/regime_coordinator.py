"""Market Regime Coordinator."""

import asyncio
from datetime import datetime, timezone
import time
from typing import Any, Optional, List, Tuple
from uuid import uuid4
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager

from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.modules.market_data.services.market_data_service import MarketDataService

from backend.app.modules.market_regime.domain.enums import MarketRegime, TradingSession
from backend.app.modules.market_regime.domain.entities import RegimeContext, MarketRegimeResult
from backend.app.modules.market_regime.domain.exceptions import RegimeException, ValidationException
from backend.app.modules.market_regime.repositories.regime_repository import RegimeRepository
from backend.app.modules.market_regime.cache.regime_cache import RegimeCache
from backend.app.modules.market_regime.publishers.regime_publisher import RegimePublisher
from backend.app.modules.market_regime.health.health_service import RegimeHealthService

from backend.app.modules.market_regime.classifiers.trend_classifier import TrendClassifier
from backend.app.modules.market_regime.classifiers.volatility_classifier import VolatilityClassifier
from backend.app.modules.market_regime.classifiers.liquidity_classifier import LiquidityClassifier
from backend.app.modules.market_regime.classifiers.structure_classifier import StructureClassifier
from backend.app.modules.market_regime.classifiers.option_flow_classifier import OptionFlowClassifier
from backend.app.modules.market_regime.classifiers.session_classifier import SessionClassifier
from backend.app.modules.market_regime.classifiers.market_quality_classifier import MarketQualityClassifier

from backend.app.modules.market_regime.services.confidence_engine import ConfidenceEngine
from backend.app.modules.market_regime.services.consensus_engine import ConsensusEngine
from backend.app.modules.market_regime.validators.regime_validator import RegimeValidator

from backend.app.shared.events.market import OptionChainUpdated, ReplayStarted
from backend.app.shared.events.indicator import IndicatorsCalculated, MarketQualityUpdated


logger = structlog.get_logger(__name__)


class RegimeCoordinator(EventSubscriber):
    """Orchestrates market regime detection using multi-factor consensus classification."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        candle_repository: CandleRepository,
        regime_repository: RegimeRepository,
        redis_manager: RedisManager,
        event_publisher: EventPublisher,
        market_data_service: MarketDataService,
        indicator_engine_service: Any,  # Avoid circular import, resolved at runtime
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="market_regime",
        )
        self._candle_repository = candle_repository
        self._regime_repository = regime_repository
        self._redis_manager = redis_manager
        self._market_data_service = market_data_service
        self._indicator_engine_service = indicator_engine_service

        # Initialize engines & classifiers
        self._trend_classifier = TrendClassifier()
        self._volatility_classifier = VolatilityClassifier()
        self._liquidity_classifier = LiquidityClassifier()
        self._structure_classifier = StructureClassifier()
        self._option_flow_classifier = OptionFlowClassifier()
        self._session_classifier = SessionClassifier()
        self._market_quality_classifier = MarketQualityClassifier()

        self._confidence_engine = ConfidenceEngine()
        self._consensus_engine = ConsensusEngine()
        self._validator = RegimeValidator()
        
        self._cache = RegimeCache(redis_manager)
        self._publisher = RegimePublisher(event_publisher)
        self._health = RegimeHealthService()

    async def analyze_regime(self, symbol: str, timeframe: str) -> MarketRegime:
        """Backwards compatible signature that delegates to the new multi-factor pipeline."""
        result = await self.process_classification(symbol, timeframe)
        return result.regime

    async def process_classification(self, symbol: str, timeframe: str) -> MarketRegimeResult:
        """Run classification pipeline: context -> validate -> classify -> consensus -> validate -> save -> publish."""
        start_time = time.perf_counter()
        try:
            # 1. Fetch candles
            candles = await self._candle_repository.get_recent(
                symbol=symbol, timeframe=timeframe, count=200
            )
            if not candles:
                raise RegimeException(f"No candle data available for symbol {symbol}")

            # 2. Fetch latest indicators
            indicator_set = await self._indicator_engine_service.calculate_all(symbol, timeframe)

            # 3. Fetch optional option chain / Greeks / MarketQuality
            option_chain = None
            try:
                option_chain = await self._market_data_service.get_option_chain(symbol)
            except Exception:
                pass

            greeks = []
            try:
                # Use flat Greek calculations if any
                pass
            except Exception:
                pass

            market_quality = indicator_set.market_quality

            # 4. Build context
            timestamp = candles[-1].timestamp
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)

            context = RegimeContext(
                symbol=symbol,
                timeframe=timeframe,
                timestamp=timestamp,
                candles=candles,
                indicator_set=indicator_set,
                option_chain=option_chain,
                greeks=greeks,
                market_quality=market_quality,
            )

            # 5. Validate input context
            self._validator.validate_context(context)

            # 6. Run all classifiers in parallel
            trend_res = self._trend_classifier.classify(context)
            vol_res = self._volatility_classifier.classify(context)
            liq_res = self._liquidity_classifier.classify(context)
            struct_res = self._structure_classifier.classify(context)
            opt_res = self._option_flow_classifier.classify(context)
            mq_res = self._market_quality_classifier.classify(context)

            expiry_date_str = option_chain.expiry.strftime("%Y-%m-%d") if option_chain else None
            session_info, session_regime = self._session_classifier.classify(timestamp, expiry_date_str)

            # 7. Consensus Resolution
            resolved_regime = self._consensus_engine.resolve(
                trend=trend_res,
                volatility=vol_res,
                structure=struct_res,
                session_info=session_info,
                session_regime=session_regime,
            )

            # 8. Calculate Overall Confidence
            confidence = self._confidence_engine.compute(
                trend=trend_res,
                volatility=vol_res,
                liquidity=liq_res,
                structure=struct_res,
                option_flow=opt_res,
            )

            # Map strategy playbooks based on resolved regime
            strategies, avoid = self._get_strategy_playbook(resolved_regime)

            # Map Risk Grade
            risk = self._determine_risk_grade(resolved_regime, vol_res.signals.get("level"))

            # 9. Build final immutable result
            result = MarketRegimeResult(
                regime=resolved_regime,
                confidence=confidence,
                quality=mq_res.grade,
                risk=risk,
                recommended_strategies=strategies,
                avoid=avoid,
                timestamp=timestamp,
                symbol=symbol,
                timeframe=timeframe,
                trend_strength=trend_res.signals.get("trend_strength"),
                volatility_level=vol_res.signals.get("level"),
                liquidity_grade=liq_res.signals.get("grade"),
                market_structure=struct_res.signals.get("market_structure"),
                option_flow_bias=opt_res.signals.get("flow_bias"),
                session_type=session_info.session_type,
                market_quality_score=mq_res.score,
            )

            # 10. Validate output result
            self._validator.validate_result(result)

            # 11. Fetch old result for transition detection
            old_result = await self._cache.get(symbol, timeframe)

            # 12. Persist to DB and Cache
            await self._regime_repository.save_result(result)
            if not old_result or old_result.regime != result.regime:
                await self._regime_repository.save_transition(old_result, result)
                self._health.record_change(result.regime.value)

            await self._cache.set(result)

            # 13. Publish transitions
            await self._publisher.publish_regime_result(result, old_result)

            # Record health telemetry
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            self._health.record_calculation(duration_ms)

            return result

        except Exception as exc:
            self._health.record_error()
            logger.exception("market_regime_process_failed", symbol=symbol, error=str(exc))
            raise RegimeException(f"Market regime processing failed: {exc}") from exc

    def _get_strategy_playbook(self, regime: MarketRegime) -> Tuple[List[str], List[str]]:
        """Map recommended strategies and strategies to avoid per regime."""
        # Mapping rules
        if regime in [MarketRegime.TRENDING_BULLISH, MarketRegime.TRENDING_UP]:
            return ["VWAP Bounce", "Trend Continuation"], ["Range Breakout Fade"]
        elif regime in [MarketRegime.TRENDING_BEARISH, MarketRegime.TRENDING_DOWN]:
            return ["EMA Pullback Short", "Trend Continuation"], ["Mean Reversion Buy"]
        elif regime in [MarketRegime.RANGE_BOUND, MarketRegime.RANGE]:
            return ["Mean Reversion", "Iron Condor"], ["Trend Continuation", "Breakout Chase"]
        elif regime == MarketRegime.BREAKOUT:
            return ["Breakout Momentum", "Straddle"], ["Mean Reversion Fade"]
        elif regime == MarketRegime.BREAKDOWN:
            return ["Breakdown Momentum", "Put Buying"], ["Mean Reversion Fade"]
        elif regime == MarketRegime.HIGH_VOLATILITY:
            return ["Option Straddle", "Volatility Scalp"], ["Iron Condor", "Credit Spreads"]
        elif regime == MarketRegime.EXPIRY_DAY:
            return ["Zero-Hero Option Spreads", "VWAP Bounce"], ["Overnight Positions"]
        else:
            return ["Mean Reversion"], ["Trend Continuation"]

    def _determine_risk_grade(self, regime: MarketRegime, vol_level: Optional[str]) -> Any:
        from backend.app.modules.market_regime.domain.enums import RiskGrade, VolatilityLevel
        if regime == MarketRegime.HIGH_VOLATILITY or vol_level == VolatilityLevel.VERY_HIGH:
            return RiskGrade.VERY_HIGH
        elif regime in [MarketRegime.BREAKOUT, MarketRegime.BREAKDOWN]:
            return RiskGrade.HIGH
        elif regime in [MarketRegime.TRENDING_BULLISH, MarketRegime.TRENDING_BEARISH]:
            return RiskGrade.MEDIUM
        return RiskGrade.LOW

    @handle(IndicatorsCalculated)
    async def on_indicators_calculated(self, event: IndicatorsCalculated) -> None:
        """Trigger regime classification automatically on fresh technical indicators."""
        # Find default timeframe (e.g. 1M or extract from payload if present)
        # IndicatorsCalculated has indicators list. Let's run for 1M
        logger.info("market_regime_on_indicators_calculated", symbol=event.symbol)
        await self.process_classification(event.symbol, "1M")

    @handle(OptionChainUpdated)
    async def on_option_chain_updated(self, event: OptionChainUpdated) -> None:
        """Trigger regime classification on new option chain updates."""
        logger.info("market_regime_on_option_chain_updated", symbol=event.symbol)
        await self.process_classification(event.symbol, "1M")

    @handle(MarketQualityUpdated)
    async def on_market_quality_updated(self, event: MarketQualityUpdated) -> None:
        """Trigger regime classification on new market quality scores."""
        logger.info("market_regime_on_market_quality_updated", symbol=event.symbol)
        await self.process_classification(event.symbol, "1M")

    @handle(ReplayStarted)
    async def on_replay_started(self, event: ReplayStarted) -> None:
        """Handle replay starts by resetting health telemetry."""
        logger.info("market_regime_replay_started", session_id=event.session_id)
        self._health = RegimeHealthService()
        self._health.record_replay()
