"""Indicator engine service."""

import json
from uuid import uuid4
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.modules.indicator_engine.domain.entities import (
    IndicatorSet,
    IndicatorValue,
)
from backend.app.modules.indicator_engine.services.calculators.adx import ADXCalculator
from backend.app.modules.indicator_engine.services.calculators.atr import ATRCalculator
from backend.app.modules.indicator_engine.services.calculators.bollinger_bands import (
    BollingerBandsCalculator,
)
from backend.app.modules.indicator_engine.services.calculators.ema import EMACalculator
from backend.app.modules.indicator_engine.services.calculators.macd import MACDCalculator
from backend.app.modules.indicator_engine.services.calculators.rsi import RSICalculator
from backend.app.modules.indicator_engine.services.calculators.supertrend import (
    SuperTrendCalculator,
)
from backend.app.modules.indicator_engine.services.calculators.volume import (
    VolumeIndicatorCalculator,
)
from backend.app.modules.indicator_engine.services.calculators.vwap import VWAPCalculator
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.shared.events.indicator import (
    ATRUpdated,
    EMAUpdated,
    IndicatorsCalculated,
    MACDUpdated,
    RSIUpdated,
    SuperTrendUpdated,
)
from backend.app.shared.events.market import CandleClosed

logger = structlog.get_logger(__name__)


class IndicatorEngineService(EventSubscriber):
    """Calculates, caches, and publishes updates for technical indicators."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        redis_manager: RedisManager,
        candle_repository: CandleRepository,
        event_publisher: EventPublisher,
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

        # Instantiate calculators
        self._ema_calc = EMACalculator()
        self._vwap_calc = VWAPCalculator()
        self._rsi_calc = RSICalculator()
        self._macd_calc = MACDCalculator()
        self._atr_calc = ATRCalculator()
        self._adx_calc = ADXCalculator()
        self._supertrend_calc = SuperTrendCalculator()
        self._bbands_calc = BollingerBandsCalculator()
        self._vol_calc = VolumeIndicatorCalculator()

        self._redis_ttl = 86400  # 1 day TTL

    async def calculate_all(self, symbol: str, timeframe: str) -> IndicatorSet:
        """Calculate all indicators for a symbol and timeframe."""
        # Retrieve recent candles (limit to 250 to cover 200 EMA)
        candles = await self._candle_repository.get_recent(
            symbol=symbol, timeframe=timeframe, count=250
        )
        if not candles:
            raise ValueError(
                f"No candles found for symbol {symbol} and timeframe {timeframe}"
            )

        latest_timestamp = candles[-1].timestamp

        # Run calculations
        ema_values = self._ema_calc.calculate(symbol, timeframe, candles)
        vwap_values = self._vwap_calc.calculate(symbol, timeframe, candles)
        rsi_values = self._rsi_calc.calculate(symbol, timeframe, candles)
        macd_values = self._macd_calc.calculate(symbol, timeframe, candles)
        atr_values = self._atr_calc.calculate(symbol, timeframe, candles)
        adx_values = self._adx_calc.calculate(symbol, timeframe, candles)
        supertrend_values = self._supertrend_calc.calculate(
            symbol, timeframe, candles
        )
        bbands_values = self._bbands_calc.calculate(symbol, timeframe, candles)
        vol_values = self._vol_calc.calculate(symbol, timeframe, candles)

        # Merge all into a flat list
        all_vals = (
            ema_values
            + vwap_values
            + rsi_values
            + macd_values
            + atr_values
            + adx_values
            + supertrend_values
            + bbands_values
            + vol_values
        )

        indicators_map = {val.name: val for val in all_vals}

        # Cache each in Redis
        redis_client = self._redis_manager.client
        for val in all_vals:
            key = f"indicator:{symbol.upper()}:{timeframe.upper()}:{val.name}"
            await redis_client.set(
                key, val.model_dump_json(), ex=self._redis_ttl
            )

        return IndicatorSet(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=latest_timestamp,
            indicators=indicators_map,
        )

    async def calculate_indicator(
        self, symbol: str, timeframe: str, indicator_name: str
    ) -> IndicatorValue:
        """Fetch a specific indicator from Redis cache or calculate it on demand."""
        key = f"indicator:{symbol.upper()}:{timeframe.upper()}:{indicator_name}"
        redis_client = self._redis_manager.client
        cached = await redis_client.get(key)
        if cached:
            return IndicatorValue.model_validate(json.loads(cached))

        # Not cached, calculate all to populate cache and return specific
        ind_set = await self.calculate_all(symbol, timeframe)
        if indicator_name in ind_set.indicators:
            return ind_set.indicators[indicator_name]

        raise ValueError(
            f"Indicator {indicator_name} is not supported or could not be calculated"
        )

    @handle(CandleClosed)
    async def on_candle_closed(self, event: CandleClosed) -> None:
        """Recalculate indicators and publish update events when a candle closes."""
        symbol = event.symbol
        timeframe = event.timeframe

        logger.info(
            "recalculating_indicators", symbol=symbol, timeframe=timeframe
        )
        try:
            ind_set = await self.calculate_all(symbol, timeframe)
            timestamp_str = ind_set.timestamp.isoformat()

            # Publish individual updates
            # 1. EMA Updates
            for period in [9, 20, 50, 200]:
                ema_name = f"EMA_{period}"
                if ema_name in ind_set.indicators:
                    ema_val = ind_set.indicators[ema_name].value
                    await self._event_publisher.publish(
                        EMAUpdated(
                            correlation_id=uuid4(),
                            symbol=symbol,
                            period=period,
                            ema_value=ema_val,
                            timestamp=timestamp_str,
                        )
                    )

            # 2. RSI Updates
            if "RSI" in ind_set.indicators:
                rsi_val = ind_set.indicators["RSI"].value
                await self._event_publisher.publish(
                    RSIUpdated(
                        correlation_id=uuid4(),
                        symbol=symbol,
                        period=14,
                        rsi_value=rsi_val,
                        timestamp=timestamp_str,
                    )
                )

            # 3. MACD Updates
            if "MACD" in ind_set.indicators:
                macd_val = ind_set.indicators["MACD"]
                await self._event_publisher.publish(
                    MACDUpdated(
                        correlation_id=uuid4(),
                        symbol=symbol,
                        macd_line=macd_val.metadata["macd_line"],
                        signal_line=macd_val.metadata["signal_line"],
                        histogram=macd_val.metadata["histogram"],
                        timestamp=timestamp_str,
                    )
                )

            # 4. ATR Updates
            if "ATR" in ind_set.indicators:
                atr_val = ind_set.indicators["ATR"].value
                await self._event_publisher.publish(
                    ATRUpdated(
                        correlation_id=uuid4(),
                        symbol=symbol,
                        period=14,
                        atr_value=atr_val,
                        timestamp=timestamp_str,
                    )
                )

            # 5. SuperTrend Updates
            if "SuperTrend" in ind_set.indicators:
                st_val = ind_set.indicators["SuperTrend"]
                await self._event_publisher.publish(
                    SuperTrendUpdated(
                        correlation_id=uuid4(),
                        symbol=symbol,
                        period=10,
                        multiplier=3.0,
                        trend_direction=st_val.metadata["trend_direction"],
                        super_trend_value=st_val.value,
                        timestamp=timestamp_str,
                    )
                )

            # 6. IndicatorsCalculated batch update
            await self._event_publisher.publish(
                IndicatorsCalculated(
                    correlation_id=uuid4(),
                    symbol=symbol,
                    indicators=list(ind_set.indicators.keys()),
                    timestamp=timestamp_str,
                )
            )

            logger.info(
                "indicators_recalculated_successfully",
                symbol=symbol,
                timeframe=timeframe,
            )

        except Exception as exc:
            logger.exception(
                "indicators_recalculation_failed",
                symbol=symbol,
                timeframe=timeframe,
                error=str(exc),
            )
