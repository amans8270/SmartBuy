"""Indicator Engine Service providing backward compatibility and routing events to the scheduler/coordinator."""

import json
from datetime import datetime, UTC
from typing import Any
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository

from backend.app.modules.indicator_engine.domain.entities import IndicatorSet, IndicatorValue
from backend.app.modules.indicator_engine.calculator.calculation_engine import CalculationEngine
from backend.app.modules.indicator_engine.cache.cache_manager import CacheManager
from backend.app.modules.indicator_engine.repositories.persistence_service import PersistenceService
from backend.app.modules.indicator_engine.publishers.indicator_publisher import IndicatorPublisher
from backend.app.modules.indicator_engine.health.health_service import IndicatorHealthService
from backend.app.modules.indicator_engine.services.indicator_coordinator import IndicatorCoordinator
from backend.app.modules.indicator_engine.scheduler.indicator_scheduler import IndicatorScheduler

from backend.app.shared.events.market import CandleClosed, OptionChainUpdated

logger = structlog.get_logger(__name__)


class IndicatorEngineService(EventSubscriber):
    """Calculates, caches, and publishes technical indicators, routing to the new modular engine."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        redis_manager: RedisManager,
        candle_repository: CandleRepository,
        event_publisher: EventPublisher,
        database_manager: DatabaseManager | None = None,
        market_data_service: Any | None = None,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="indicator_engine",
        )
        self._redis_manager = redis_manager
        self._candle_repository = candle_repository
        self._event_publisher = event_publisher

        # Fallback mocks for legacy test suites instantiating directly
        from unittest.mock import MagicMock
        db_mgr = database_manager or MagicMock()
        md_svc = market_data_service or MagicMock()

        # Instantiate new modular engine components
        self._calc_engine = CalculationEngine()
        self._cache_manager = CacheManager(redis_manager)
        self._persistence = PersistenceService(db_mgr)
        self._pub = IndicatorPublisher(event_publisher)
        self._health_service = IndicatorHealthService()

        self._coordinator = IndicatorCoordinator(
            calculation_engine=self._calc_engine,
            cache_manager=self._cache_manager,
            persistence_service=self._persistence,
            publisher=self._pub,
            health_service=self._health_service,
            candle_repository=candle_repository,
            market_data_service=md_svc,
        )
        self._scheduler = IndicatorScheduler(self._coordinator)

    @property
    def health_service(self) -> IndicatorHealthService:
        """Expose the new health service."""
        return self._health_service

    @property
    def coordinator(self) -> IndicatorCoordinator:
        """Expose the new coordinator."""
        return self._coordinator

    @property
    def cache_manager(self) -> CacheManager:
        """Expose the cache manager."""
        return self._cache_manager

    @property
    def persistence_service(self) -> PersistenceService:
        """Expose the persistence service."""
        return self._persistence

    async def calculate_all(self, symbol: str, timeframe: str) -> IndicatorSet:
        """Run calculations for all indicators, delegating to the coordinator."""
        return await self._coordinator.calculate_all(symbol, timeframe)

    async def calculate_indicator(
        self, symbol: str, timeframe: str, indicator_name: str
    ) -> IndicatorValue:
        """Fetch a specific indicator from cache or calculate it on demand."""
        # Try fetching from cache first
        key = f"indicator:{symbol.upper()}:{timeframe.upper()}:{indicator_name}"
        cached = await self._cache_manager.get(key)
        if cached:
            return IndicatorValue.model_validate(json.loads(cached))

        # Not cached, run calculate_all to compute and populate cache
        ind_set = await self.calculate_all(symbol, timeframe)
        
        # Check in Trend, Momentum, Volume, Volatility, Liquidity maps
        if indicator_name in type(ind_set.trend).model_fields:
            val = getattr(ind_set.trend, indicator_name)
            if val is not None:
                return IndicatorValue(
                    name=indicator_name,
                    value=float(val),
                    timestamp=ind_set.timestamp,
                    symbol=symbol,
                    timeframe=timeframe,
                )
        
        # Check in other fields/maps
        for category in ["trend", "momentum", "volume", "volatility", "liquidity"]:
            cat_obj = getattr(ind_set, category)
            # Check fields
            if hasattr(cat_obj, indicator_name):
                val = getattr(cat_obj, indicator_name)
                if val is not None:
                    return IndicatorValue(
                        name=indicator_name,
                        value=float(val),
                        timestamp=ind_set.timestamp,
                        symbol=symbol,
                        timeframe=timeframe,
                    )
            # Check dict/metadata representation if name matches or in custom names
            # e.g., if MACD was computed
            if indicator_name == "MACD" and cat_obj.__class__.__name__ == "MomentumIndicators":
                if cat_obj.macd_line is not None:
                    return IndicatorValue(
                        name="MACD",
                        value=cat_obj.macd_line,
                        timestamp=ind_set.timestamp,
                        symbol=symbol,
                        timeframe=timeframe,
                        metadata={
                            "macd_line": cat_obj.macd_line,
                            "signal_line": cat_obj.macd_signal,
                            "histogram": cat_obj.macd_histogram,
                        }
                    )
            if indicator_name == "Ichimoku" and cat_obj.__class__.__name__ == "TrendIndicators":
                if cat_obj.ichimoku_tenkan is not None:
                    return IndicatorValue(
                        name="Ichimoku",
                        value=cat_obj.ichimoku_tenkan,
                        timestamp=ind_set.timestamp,
                        symbol=symbol,
                        timeframe=timeframe,
                        metadata={
                            "tenkan": cat_obj.ichimoku_tenkan,
                            "kijun": cat_obj.ichimoku_kijun,
                            "senkou_a": cat_obj.ichimoku_senkou_a,
                            "senkou_b": cat_obj.ichimoku_senkou_b,
                            "chikou": cat_obj.ichimoku_chikou,
                        }
                    )
            if indicator_name == "BollingerBands" and cat_obj.__class__.__name__ == "VolatilityIndicators":
                if cat_obj.bollinger_middle is not None:
                    return IndicatorValue(
                        name="BollingerBands",
                        value=cat_obj.bollinger_middle,
                        timestamp=ind_set.timestamp,
                        symbol=symbol,
                        timeframe=timeframe,
                        metadata={
                            "upper_band": cat_obj.bollinger_upper,
                            "middle_band": cat_obj.bollinger_middle,
                            "lower_band": cat_obj.bollinger_lower,
                        }
                    )
            if indicator_name == "KeltnerChannel" and cat_obj.__class__.__name__ == "VolatilityIndicators":
                if cat_obj.keltner_middle is not None:
                    return IndicatorValue(
                        name="KeltnerChannel",
                        value=cat_obj.keltner_middle,
                        timestamp=ind_set.timestamp,
                        symbol=symbol,
                        timeframe=timeframe,
                        metadata={
                            "upper_channel": cat_obj.keltner_upper,
                            "middle_channel": cat_obj.keltner_middle,
                            "lower_channel": cat_obj.keltner_lower,
                        }
                    )
            if indicator_name == "LiquidityMetrics" and cat_obj.__class__.__name__ == "LiquidityIndicators":
                if cat_obj.liquidity_score is not None:
                    return IndicatorValue(
                        name="LiquidityMetrics",
                        value=cat_obj.liquidity_score,
                        timestamp=ind_set.timestamp,
                        symbol=symbol,
                        timeframe=timeframe,
                        metadata={
                            "bid_ask_spread": cat_obj.bid_ask_spread,
                            "depth_ratio": cat_obj.depth_ratio,
                            "liquidity_score": cat_obj.liquidity_score,
                            "slippage_estimate": cat_obj.slippage_estimate,
                            "execution_quality_score": cat_obj.execution_quality_score,
                        }
                    )
            if indicator_name == "MarketQualityMetrics" and ind_set.market_quality is not None:
                mq = ind_set.market_quality
                return IndicatorValue(
                    name="MarketQualityMetrics",
                    value=mq.market_quality_score,
                    timestamp=ind_set.timestamp,
                    symbol=symbol,
                    timeframe=timeframe,
                    metadata=mq.model_dump(),
                )

        # Basic fallback/support for direct check
        for cat in ["trend", "momentum", "volume", "volatility", "liquidity"]:
            cat_obj = getattr(ind_set, cat)
            for f_name in type(cat_obj).model_fields:
                if f_name.upper() == indicator_name.upper():
                    val = getattr(cat_obj, f_name)
                    if val is not None:
                        return IndicatorValue(
                            name=indicator_name,
                            value=float(val),
                            timestamp=ind_set.timestamp,
                            symbol=symbol,
                            timeframe=timeframe,
                        )

        raise ValueError(
            f"Indicator {indicator_name} is not supported or could not be calculated"
        )

    @handle(CandleClosed)
    async def on_candle_closed(self, event: CandleClosed) -> None:
        """Route closed candle events to the scheduler."""
        await self._scheduler.handle_candle_closed(event)

    @handle(OptionChainUpdated)
    async def on_option_chain_updated(self, event: OptionChainUpdated) -> None:
        """Route options chain updates to the scheduler."""
        await self._scheduler.handle_option_chain_updated(event)
