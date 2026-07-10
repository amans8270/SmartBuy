"""Event publisher for technical indicator events."""

from datetime import datetime
from uuid import uuid4
import structlog
from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.shared.events.indicator import (
    EMAUpdated,
    RSIUpdated,
    MACDUpdated,
    ATRUpdated,
    SuperTrendUpdated,
    IndicatorsCalculated,
)
from backend.app.shared.events.market import VWAPUpdated

logger = structlog.get_logger(__name__)


class IndicatorPublisher:
    """Publishes technical indicator updates to the event bus."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._publisher = event_publisher

    async def publish_indicators(
        self, symbol: str, timeframe: str, timestamp: datetime, indicators: dict[str, list[IndicatorValue]]
    ) -> None:
        """Publish events for updated indicators."""
        timestamp_str = timestamp.isoformat()

        # Publish individual updates based on calculations
        # 1. EMA
        for period in [9, 12, 20, 26, 50, 100, 200]:
            name = f"EMA_{period}"
            if name in indicators:
                val = indicators[name][-1].value
                await self._publisher.publish(
                    EMAUpdated(
                        correlation_id=uuid4(),
                        symbol=symbol,
                        period=period,
                        ema_value=val,
                        timestamp=timestamp_str,
                    )
                )

        # 2. RSI
        if "RSI" in indicators:
            val = indicators["RSI"][-1].value
            await self._publisher.publish(
                RSIUpdated(
                    correlation_id=uuid4(),
                    symbol=symbol,
                    period=14,
                    rsi_value=val,
                    timestamp=timestamp_str,
                )
            )

        # 3. MACD
        if "MACD" in indicators:
            val = indicators["MACD"][-1]
            await self._publisher.publish(
                MACDUpdated(
                    correlation_id=uuid4(),
                    symbol=symbol,
                    macd_line=val.metadata["macd_line"],
                    signal_line=val.metadata["signal_line"],
                    histogram=val.metadata["histogram"],
                    timestamp=timestamp_str,
                )
            )

        # 4. ATR
        if "ATR" in indicators:
            val = indicators["ATR"][-1].value
            await self._publisher.publish(
                ATRUpdated(
                    correlation_id=uuid4(),
                    symbol=symbol,
                    period=14,
                    atr_value=val,
                    timestamp=timestamp_str,
                )
            )

        # 5. SuperTrend
        if "SuperTrend" in indicators:
            val = indicators["SuperTrend"][-1]
            await self._publisher.publish(
                SuperTrendUpdated(
                    correlation_id=uuid4(),
                    symbol=symbol,
                    period=10,
                    multiplier=3.0,
                    trend_direction=val.metadata["trend_direction"],
                    super_trend_value=val.value,
                    timestamp=timestamp_str,
                )
            )

        # 6. VWAP
        if "VWAP" in indicators:
            val = indicators["VWAP"][-1].value
            await self._publisher.publish(
                VWAPUpdated(
                    correlation_id=uuid4(),
                    symbol=symbol,
                    vwap=val,
                    cumulative_volume=1.0,
                    cumulative_turnover=1.0,
                    period=timeframe,
                )
            )

        # 7. Batch indicators calculated
        indicator_names = list(indicators.keys())
        await self._publisher.publish(
            IndicatorsCalculated(
                correlation_id=uuid4(),
                symbol=symbol,
                indicators=indicator_names,
                timestamp=timestamp_str,
                indicator_set={name: vals[-1].value for name, vals in indicators.items()},
            )
        )
