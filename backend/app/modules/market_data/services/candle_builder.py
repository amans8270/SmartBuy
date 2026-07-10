"""Build OHLCV candles from ticks."""

from datetime import datetime, timedelta
from uuid import uuid4

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.market_data.domain.entities import Candle, Tick
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.shared.events.market import CandleClosed

logger = structlog.get_logger(__name__)

_TIMEFRAME_MINUTES = {"1M": 1, "3M": 3, "5M": 5, "15M": 15}


class CandleBuilder:
    """Aggregate ticks into candles across configured timeframes."""

    def __init__(
        self,
        candle_repository: CandleRepository | None = None,
        event_publisher: EventPublisher | None = None,
        *,
        timeframes: tuple[str, ...] = ("1M", "3M", "5M", "15M"),
    ) -> None:
        self._candle_repository = candle_repository
        self._event_publisher = event_publisher
        self._timeframes = tuple(timeframe.upper() for timeframe in timeframes)
        self._active_candles: dict[tuple[str, str], Candle] = {}

    async def process_tick(self, tick: Tick) -> list[Candle]:
        """Process a tick and return candles closed by this tick."""

        closed_candles: list[Candle] = []
        for timeframe in self._timeframes:
            closed = await self._process_tick_for_timeframe(tick, timeframe)
            if closed is not None:
                closed_candles.append(closed)
        return closed_candles

    def get_active_candle(self, symbol: str, timeframe: str) -> Candle | None:
        """Return the active in-progress candle."""

        return self._active_candles.get((symbol.upper(), timeframe.upper()))

    async def _process_tick_for_timeframe(self, tick: Tick, timeframe: str) -> Candle | None:
        key = (tick.symbol, timeframe)
        bucket_start = _bucket_start(tick.timestamp, timeframe)
        current = self._active_candles.get(key)
        if current is None:
            self._active_candles[key] = _new_candle(tick, timeframe, bucket_start)
            return None
        if bucket_start <= current.timestamp:
            self._active_candles[key] = _update_candle(current, tick)
            return None

        closed = current
        self._active_candles[key] = _new_candle(tick, timeframe, bucket_start)
        await self._close_candle(closed)
        return closed

    async def _close_candle(self, candle: Candle) -> None:
        if self._candle_repository is not None:
            await self._candle_repository.save(candle)
        if self._event_publisher is not None:
            await self._event_publisher.publish(
                CandleClosed(
                    correlation_id=uuid4(),
                    symbol=candle.symbol,
                    timeframe=candle.timeframe,
                    open=candle.open,
                    high=candle.high,
                    low=candle.low,
                    close=candle.close,
                    volume=candle.volume,
                    candle_timestamp=candle.timestamp.isoformat(),
                ),
            )
        try:
            from backend.app.modules.market_data.websocket.market_ws import ws_manager
            await ws_manager.broadcast_candle(candle)
        except Exception as exc:
            logger.error("candle_ws_broadcast_failed", error=str(exc))
        logger.info(
            "market_candle_closed",
            symbol=candle.symbol,
            timeframe=candle.timeframe,
            timestamp=candle.timestamp.isoformat(),
            close=candle.close,
        )


def _bucket_start(timestamp: datetime, timeframe: str) -> datetime:
    minutes = _TIMEFRAME_MINUTES[timeframe]
    minute = timestamp.minute - (timestamp.minute % minutes)
    return timestamp.replace(minute=minute, second=0, microsecond=0)


def _new_candle(tick: Tick, timeframe: str, timestamp: datetime) -> Candle:
    return Candle(
        symbol=tick.symbol,
        timeframe=timeframe,
        open=tick.price,
        high=tick.price,
        low=tick.price,
        close=tick.price,
        volume=tick.volume,
        oi=tick.oi,
        timestamp=timestamp,
    )


def _update_candle(candle: Candle, tick: Tick) -> Candle:
    return candle.model_copy(
        update={
            "high": max(candle.high, tick.price),
            "low": min(candle.low, tick.price),
            "close": tick.price,
            "volume": candle.volume + tick.volume,
            "oi": tick.oi if tick.oi is not None else candle.oi,
        },
    )


def timeframe_duration(timeframe: str) -> timedelta:
    """Return a timeframe duration."""

    return timedelta(minutes=_TIMEFRAME_MINUTES[timeframe.upper()])
