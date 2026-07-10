"""Market regime detector service."""

from datetime import datetime, timezone
from uuid import uuid4
import structlog

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.redis.manager import RedisManager
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.modules.market_regime.domain.enums import MarketRegime
from backend.app.modules.market_regime.domain.events import RegimeChanged
from backend.app.modules.market_regime.repositories.regime_repository import RegimeRepository

logger = structlog.get_logger(__name__)


class RegimeDetector:
    """Classifies the market regime for a symbol and timeframe."""

    def __init__(
        self,
        candle_repository: CandleRepository,
        regime_repository: RegimeRepository,
        redis_manager: RedisManager,
        event_publisher: EventPublisher,
    ) -> None:
        self._candle_repository = candle_repository
        self._regime_repository = regime_repository
        self._redis_manager = redis_manager
        self._event_publisher = event_publisher
        self._redis_ttl = 86400  # 1 day TTL

    async def analyze_regime(self, symbol: str, timeframe: str) -> MarketRegime:
        """Fetch candles, calculate indicator rules, update cache/DB, publish event."""
        # 1. Fetch candles
        candles = await self._candle_repository.get_recent(
            symbol=symbol, timeframe=timeframe, count=100
        )
        if not candles:
            raise ValueError(
                f"No candle data available to analyze regime for {symbol}"
            )

        # Convert to pandas to run vectorized calculations
        from backend.app.modules.indicator_engine.services.calculators.base import (
            BaseCalculator,
        )

        class TempCalc(BaseCalculator):

            def calculate(
                self, symbol: str, timeframe: str, candles: list
            ) -> list:
                return []

        df = TempCalc()._candles_to_df(candles)

        if len(df) < 50:
            # Not enough data, return RANGE as default
            return MarketRegime.RANGE

        close = df["close"]
        high = df["high"]
        low = df["low"]
        volume = df["volume"]

        # EMAs
        ema9 = close.ewm(span=9, adjust=False).mean()
        ema20 = close.ewm(span=20, adjust=False).mean()
        ema50 = close.ewm(span=50, adjust=False).mean()

        # ADX
        high_diff = df["high"] - df["high"].shift(1)
        low_diff = df["low"].shift(1) - df["low"]
        plus_dm = high_diff.where((high_diff > low_diff) & (high_diff > 0), 0.0)
        minus_dm = low_diff.where((low_diff > high_diff) & (low_diff > 0), 0.0)

        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift(1)).abs()
        low_close = (df["low"] - df["close"].shift(1)).abs()
        tr = pd_concat([high_low, high_close, low_close]).max(axis=1)
        tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]

        tr_smoothed = tr.ewm(alpha=1.0 / 14, adjust=False).mean()
        plus_dm_smoothed = plus_dm.ewm(alpha=1.0 / 14, adjust=False).mean()
        minus_dm_smoothed = minus_dm.ewm(alpha=1.0 / 14, adjust=False).mean()

        plus_di = 100.0 * (plus_dm_smoothed / tr_smoothed).fillna(0.0)
        minus_di = 100.0 * (minus_dm_smoothed / tr_smoothed).fillna(0.0)
        di_sum = plus_di + minus_di
        di_diff = (plus_di - minus_di).abs()
        dx = 100.0 * (di_diff / di_sum).fillna(0.0)
        adx = dx.ewm(alpha=1.0 / 14, adjust=False).mean()

        # ATR
        atr = tr.ewm(alpha=1.0 / 14, adjust=False).mean()
        atr_20_avg = atr.rolling(window=20).mean()

        # Bollinger Bands
        bb_mid = close.rolling(20).mean()
        bb_std = close.rolling(20).std()
        bb_upper = bb_mid + 2 * bb_std
        bb_lower = bb_mid - 2 * bb_std

        # Volume MA
        volume_ma = volume.rolling(20).mean()

        # Get latest values
        last_close = float(close.iloc[-1])
        last_volume = float(volume.iloc[-1])
        last_ema9 = float(ema9.iloc[-1])
        last_ema20 = float(ema20.iloc[-1])
        last_ema50 = float(ema50.iloc[-1])
        last_adx = float(adx.iloc[-1])
        last_atr = float(atr.iloc[-1])
        last_atr_avg = float(atr_20_avg.iloc[-1])
        last_bb_upper = float(bb_upper.iloc[-1])
        last_bb_lower = float(bb_lower.iloc[-1])
        last_vol_ma = float(volume_ma.iloc[-1])

        # Apply classification rules
        if last_atr > 1.5 * last_atr_avg:
            new_regime = MarketRegime.HIGH_VOLATILITY
        elif last_atr < 0.5 * last_atr_avg:
            new_regime = MarketRegime.LOW_VOLATILITY
        elif (
            last_close > last_bb_upper or last_close < last_bb_lower
        ) and last_volume > 1.5 * last_vol_ma:
            new_regime = MarketRegime.BREAKOUT
        elif last_ema9 > last_ema20 > last_ema50 and last_adx > 25:
            new_regime = MarketRegime.TRENDING_UP
        elif last_ema9 < last_ema20 < last_ema50 and last_adx > 25:
            new_regime = MarketRegime.TRENDING_DOWN
        elif last_adx < 20 and last_bb_lower <= last_close <= last_bb_upper:
            new_regime = MarketRegime.RANGE
        else:
            # Fallback to general indicators
            if last_adx > 20:
                new_regime = (
                    MarketRegime.TRENDING_UP
                    if last_close > last_ema20
                    else MarketRegime.TRENDING_DOWN
                )
            else:
                new_regime = MarketRegime.RANGE

        # 4. Handle caching and state change
        redis_client = self._redis_manager.client
        redis_key = f"regime:{symbol.upper()}:{timeframe.upper()}"
        cached_regime_val = await redis_client.get(redis_key)

        timestamp = df["timestamp"].iloc[-1]
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        # Trigger RegimeChanged event and store in PostgreSQL if changed
        if cached_regime_val != new_regime.value:
            old_regime = cached_regime_val or "UNKNOWN"

            # Persist to DB
            metadata = {
                "close": last_close,
                "ema9": last_ema9,
                "ema20": last_ema20,
                "ema50": last_ema50,
                "adx": last_adx,
                "atr": last_atr,
                "atr_20_avg": last_atr_avg,
                "bb_upper": last_bb_upper,
                "bb_lower": last_bb_lower,
                "volume": last_volume,
                "volume_ma": last_vol_ma,
            }
            await self._regime_repository.save(
                symbol=symbol,
                timeframe=timeframe,
                regime=new_regime,
                timestamp=timestamp,
                metadata=metadata,
            )

            # Publish event
            event = RegimeChanged(
                correlation_id=uuid4(),
                symbol=symbol,
                timeframe=timeframe,
                old_regime=old_regime,
                new_regime=new_regime.value,
                timestamp=timestamp.isoformat(),
            )
            await self._event_publisher.publish(event)

            # Update cache
            await redis_client.set(
                redis_key, new_regime.value, ex=self._redis_ttl
            )
            logger.info(
                "market_regime_changed",
                symbol=symbol,
                timeframe=timeframe,
                old_regime=old_regime,
                new_regime=new_regime.value,
            )

        return new_regime


def pd_concat(series_list: list) -> any:
    """Helper to concatenate series without importing pandas at top-level."""
    import pandas as pd

    return pd.concat(series_list, axis=1)
