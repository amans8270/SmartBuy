"""Strategy Coordinator."""

import asyncio
from datetime import datetime, timezone
import time
from typing import Any, Dict, List, Optional
from uuid import uuid4
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import SystemState
from backend.app.modules.position.services.position_manager import PositionManager

from backend.app.modules.strategy_engine.domain.entities import Strategy, StrategyEvaluationResult, StrategyRanking
from backend.app.modules.strategy_engine.domain.enums import TradingSession, StrategyStatus
from backend.app.modules.strategy_engine.domain.exceptions import StrategyException
from backend.app.modules.strategy_engine.repositories.strategy_repository import StrategyRepository
from backend.app.modules.strategy_engine.registry.strategy_loader import StrategyLoader
from backend.app.modules.strategy_engine.registry.strategy_registry import StrategyRegistry
from backend.app.modules.strategy_engine.evaluator.strategy_evaluator import StrategyEvaluator
from backend.app.modules.strategy_engine.scoring.scoring_engine import ScoringEngine
from backend.app.modules.strategy_engine.ranking.ranking_engine import RankingEngine
from backend.app.modules.strategy_engine.validator.strategy_validator import StrategyValidator
from backend.app.modules.strategy_engine.events.strategy_publisher import StrategyPublisher
from backend.app.modules.strategy_engine.health.health_service import StrategyHealthService
from backend.app.modules.strategy_engine.cache.strategy_cache import StrategyCache
from backend.app.modules.strategy_engine.services.opportunity_engine import TradeOpportunityEngine

from backend.app.shared.events.indicator import IndicatorsCalculated, MarketQualityUpdated
from backend.app.shared.events.market import OptionChainUpdated, ReplayStarted, SnapshotCreated
from backend.app.shared.events.strategy import SignalDetected
from backend.app.modules.market_regime.domain.events import RegimeChanged

logger = structlog.get_logger(__name__)


class StrategyCoordinator(EventSubscriber):
    """Orchestrates strategy evaluation, scoring, ranking, and candidate opportunity scanning."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        strategy_repository: StrategyRepository,
        state_machine: StateMachine,
        position_manager: PositionManager,
        event_publisher: EventPublisher,
        redis_manager: RedisManager,
        market_data_service: Any,  # Avoid circular import, resolved at runtime
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="strategy_engine",
        )
        self._repository = strategy_repository
        self._state_machine = state_machine
        self._position_manager = position_manager
        
        # Loader & Registry
        self._loader = StrategyLoader(self._repository)
        self.registry = StrategyRegistry(self._loader)

        # Internals
        self._evaluator = StrategyEvaluator()
        self._scoring_engine = ScoringEngine()
        self._ranking_engine = RankingEngine()
        self._validator = StrategyValidator()
        self._opportunity_engine = TradeOpportunityEngine(market_data_service)
        
        self._cache = StrategyCache(redis_manager)
        self._publisher = StrategyPublisher(event_publisher)
        self.health = StrategyHealthService()

    async def initialize_strategies(self) -> None:
        """Seed default strategies and populate local registry cache."""
        await self.registry.initialize()

    async def evaluate_all_strategies(self, symbol: str, timeframe: str) -> List[StrategyRanking]:
        """Execute the entire strategy evaluation, scoring, and ranking lifecycle."""
        start_time = time.perf_counter()
        try:
            # 1. State check
            current_state = self._state_machine.get_current_state()
            if current_state != SystemState.MARKET_ANALYSIS:
                logger.debug("strategy_coordinator_skipped_wrong_state", current_state=current_state.value)
                return []

            # 2. Position check
            active_position = self._position_manager.get_active_position()
            if active_position is not None:
                logger.debug("strategy_coordinator_skipped_active_position_exists")
                return []

            # 3. Gather unified context from cache or repository defaults
            # (In production, we pull latest cached snapshot metrics from Redis)
            # Fallbacks:
            current_regime = "RANGE_BOUND"
            trend_strength = "NONE"
            trend_strength_score = 50.0
            volatility_level = "NORMAL"
            liquidity_grade = "GOOD"
            liquidity_score = 75.0
            option_flow_bias = "NEUTRAL"
            current_session = TradingSession.MORNING_TREND
            is_expiry_day = False
            market_quality_score = 70.0
            regime_confidence = 80.0

            # Pull cached regime and quality if available
            client = self._cache._redis_manager.client
            try:
                regime_cached = await client.get(f"regime:{symbol.upper()}:{timeframe.upper()}:current")
                if regime_cached:
                    current_regime = regime_cached
                
                conf_cached = await client.get(f"regime:{symbol.upper()}:{timeframe.upper()}:confidence")
                if conf_cached:
                    regime_confidence = float(conf_cached)

                qual_cached = await client.get(f"regime:{symbol.upper()}:{timeframe.upper()}:quality")
                if qual_cached:
                    # Map grade to base score
                    grade_map = {"A": 90.0, "B": 75.0, "C": 60.0, "D": 45.0, "F": 20.0}
                    market_quality_score = grade_map.get(qual_cached, 70.0)
            except Exception:
                pass

            # Mock flat market_data structure for conditions
            market_data = {
                "LTP": 100.0,
                "VWAP": 99.5,
                "RSI_14": 55.0,
                "EMA_9": 101.0,
                "EMA_20": 100.0,
            }

            # 4. Evaluate each registered strategy
            results: List[StrategyEvaluationResult] = []
            strategies = self.registry.get_all()

            for strategy in strategies:
                # Validate strategy config before evaluating
                self._validator.validate(strategy)

                # Run evaluation (prerequisites + conditions)
                res = self._evaluator.evaluate(
                    strategy=strategy,
                    symbol=symbol,
                    timeframe=timeframe,
                    current_regime=current_regime,
                    trend_strength=trend_strength,
                    trend_strength_score=trend_strength_score,
                    volatility_level=volatility_level,
                    liquidity_grade=liquidity_grade,
                    liquidity_score=liquidity_score,
                    option_flow_bias=option_flow_bias,
                    current_session=current_session,
                    is_expiry_day=is_expiry_day,
                    market_quality_score=market_quality_score,
                    regime_confidence=regime_confidence,
                    market_data=market_data,
                )

                # If eligible, calculate dynamic match score
                if res.eligible:
                    score = self._scoring_engine.compute(
                        strategy=strategy,
                        current_regime=current_regime,
                        trend_strength=trend_strength,
                        trend_strength_score=trend_strength_score,
                        volatility_level=volatility_level,
                        liquidity_grade=liquidity_grade,
                        liquidity_score=liquidity_score,
                        option_flow_bias=option_flow_bias,
                        market_quality_score=market_quality_score,
                        regime_confidence=regime_confidence,
                    )
                    # Override default rule score with the dynamic match score
                    res = res.model_copy(update={"score": score})

                results.append(res)
                await self._repository.save_evaluation(res)

            # 5. Rank eligible strategies
            rankings = self._ranking_engine.rank(results)
            await self._repository.save_ranking(rankings, datetime.now(timezone.utc))

            # 6. Scan Trade Opportunities for Research AI
            await self._opportunity_engine.scan_opportunities(symbol, timeframe, rankings, market_data)

            # 7. Write to cache
            eligible_names = [r.strategy_name for r in results if r.eligible]
            await self._cache.set_eligible_strategies(symbol, timeframe, eligible_names)
            await self._cache.set_rankings(symbol, timeframe, rankings)

            # 8. Publish events
            await self._publisher.publish_evaluation_results(symbol, timeframe, results, rankings)

            # Record health telemetry
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            eligible_cnt = len(eligible_names)
            rejected_cnt = len(results) - eligible_cnt
            scores = [r.score for r in results if r.eligible]
            self.health.record_evaluation(duration_ms, eligible_cnt, rejected_cnt, scores)

            return rankings

        except Exception as exc:
            logger.exception("strategy_coordinator_evaluation_failed", symbol=symbol, error=str(exc))
            raise StrategyException(f"Strategy evaluation failed: {exc}") from exc

    # ── Event Subscribers ─────────────────────────────────────────────────────

    @handle(IndicatorsCalculated)
    async def on_indicators_calculated(self, event: IndicatorsCalculated) -> None:
        """Trigger strategy evaluation on fresh technical indicators."""
        logger.info("strategy_coordinator_on_indicators_calculated", symbol=event.symbol)
        await self.evaluate_all_strategies(event.symbol, "1M")

    @handle(RegimeChanged)
    async def on_regime_changed(self, event: RegimeChanged) -> None:
        """Trigger strategy evaluation on market regime transitions."""
        logger.info("strategy_coordinator_on_regime_changed", symbol=event.symbol, regime=event.new_regime)
        await self.evaluate_all_strategies(event.symbol, "1M")

    @handle(MarketQualityUpdated)
    async def on_market_quality_updated(self, event: MarketQualityUpdated) -> None:
        """Trigger strategy evaluation on market quality updates."""
        logger.info("strategy_coordinator_on_market_quality_updated", symbol=event.symbol)
        await self.evaluate_all_strategies(event.symbol, "1M")

    @handle(SnapshotCreated)
    async def on_snapshot_created(self, event: SnapshotCreated) -> None:
        """Trigger strategy evaluation on fresh snapshots."""
        logger.info("strategy_coordinator_on_snapshot_created", symbol=event.symbol)
        await self.evaluate_all_strategies(event.symbol, "1M")

    @handle(ReplayStarted)
    async def on_replay_started(self, event: ReplayStarted) -> None:
        """Handle replay starts by resetting health telemetry."""
        logger.info("strategy_coordinator_replay_started", session_id=event.session_id)
        self.health = StrategyHealthService()
        self.health.record_replay()
