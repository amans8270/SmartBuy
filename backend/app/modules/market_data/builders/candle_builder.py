"""OHLCV Candle aggregate builder."""

from datetime import datetime, timedelta
import structlog
from backend.app.modules.market_data.domain.entities import Candle, Tick
from backend.app.modules.market_data.storage.persistence_service import PersistenceService
from backend.app.modules.market_data.cache.cache_manager import CacheManager
from backend.app.modules.market_data.publishers.market_publisher import MarketPublisher

logger = structlog.get_logger(__name__)

_TIMEFRAME_MINUTES = {
    "1M": 1,
    "5M": 5,
    "15M": 15,
    "DAILY": 1440,
    "1D": 1440,
}


class CandleBuilder:
    """Aggregates ticks into timeframe candles and manages their state."""

    def __init__(
        self,
        persistence_service: PersistenceService,
        cache_manager: CacheManager,
        publisher: MarketPublisher,
        timeframes: tuple[str, ...] = ("1M", "5M", "15M", "DAILY"),
    ) -> None:
        self._persistence = persistence_service
        self._cache = cache_manager
        self._publisher = publisher
        self._timeframes = tuple(tf.upper() for tf in timeframes)
        # Maps (symbol, timeframe) -> active Candle
        self._active_candles: dict[tuple[str, str], Candle] = {}

    def get_active_candle(self, symbol: str, timeframe: str) -> Candle | None:
        """Return the active in-progress candle."""
        return self._active_candles.get((symbol.upper(), timeframe.upper()))

    async def process_tick(self, tick: Tick) -> list[Candle]:
        """Aggregate tick into all timeframes. Returns closed candles."""
        closed_candles = []
        for timeframe in self._timeframes:
            closed = await self._process_tick_for_timeframe(tick, timeframe)
            if closed:
                closed_candles.append(closed)
        return closed_candles

    async def _process_tick_for_timeframe(self, tick: Tick, timeframe: str) -> Candle | None:
        key = (tick.instrument, timeframe)
        bucket_start = _bucket_start(tick.timestamp, timeframe)
        current = self._active_candles.get(key)

        # 1. If no active candle, start a new one
        if current is None:
            new_c = _new_candle(tick, timeframe, bucket_start)
            self._active_candles[key] = new_c
            await self._publisher.publish_candle_started(new_c)
            await self._cache.set_latest_candle(new_c)
            return None

        # 2. If tick is within current candle's bucket, update it
        if bucket_start <= current.timestamp:
            updated_c = _update_candle(current, tick)
            self._active_candles[key] = updated_c
            await self._publisher.publish_candle_updated(updated_c)
            await self._cache.set_latest_candle(updated_c)
            return None

        # 3. New bucket started: close active candle and start a new one
        closed_c = current
        new_c = _new_candle(tick, timeframe, bucket_start)
        self._active_candles[key] = new_c

        # Persist, cache, and publish close
        await self._persistence.save_candle(closed_c)
        await self._publisher.publish_candle_closed(closed_c)
        await self._cache.set_latest_candle(closed_c)

        # Publish new candle start
        await self._publisher.publish_candle_started(new_c)
        await self._cache.set_latest_candle(new_c)

        return closed_c


def _bucket_start(timestamp: datetime, timeframe: str) -> datetime:
    minutes = _TIMEFRAME_MINUTES.get(timeframe, 1)
    if timeframe in ("DAILY", "1D"):
        return timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
    minute = timestamp.minute - (timestamp.minute % minutes)
    return timestamp.replace(minute=minute, second=0, microsecond=0)


def _new_candle(tick: Tick, timeframe: str, timestamp: datetime) -> Candle:
    return Candle(
        instrument=tick.instrument,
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
    """Return timedelta duration for a given timeframe string."""
    tf = timeframe.upper()
    if tf == "1M":
        return timedelta(minutes=1)
    if tf == "5M":
        return timedelta(minutes=5)
    if tf == "15M":
        return timedelta(minutes=15)
    if tf in ("DAILY", "1D"):
        return timedelta(days=1)
    return timedelta(minutes=1)
