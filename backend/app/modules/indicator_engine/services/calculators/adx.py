"""ADX indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class ADXCalculator(BaseCalculator):
    """Calculates Average Directional Index (ADX) Wilder's smoothed."""

    def __init__(self, period: int = 14) -> None:
        self.period = period

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return ADX value for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        val = 0.0

        if len(df) >= self.period * 2:
            # 1. Calculate TR, +DM, -DM
            high_diff = df["high"] - df["high"].shift(1)
            low_diff = df["low"].shift(1) - df["low"]

            plus_dm = plus_dm_series(high_diff, low_diff)
            minus_dm = minus_dm_series(high_diff, low_diff)

            high_low = df["high"] - df["low"]
            high_close = (df["high"] - df["close"].shift(1)).abs()
            low_close = (df["low"] - df["close"].shift(1)).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]

            # 2. Wilder's smoothing
            alpha = 1.0 / self.period
            tr_smoothed = tr.ewm(alpha=alpha, adjust=False).mean()
            plus_dm_smoothed = plus_dm.ewm(alpha=alpha, adjust=False).mean()
            minus_dm_smoothed = minus_dm.ewm(alpha=alpha, adjust=False).mean()

            # 3. Calculate +DI, -DI
            plus_di = 100.0 * (plus_dm_smoothed / tr_smoothed)
            minus_di = 100.0 * (minus_dm_smoothed / tr_smoothed)
            plus_di.fillna(0.0, inplace=True)
            minus_di.fillna(0.0, inplace=True)

            # 4. Calculate DX
            di_sum = plus_di + minus_di
            di_diff = (plus_di - minus_di).abs()
            dx = 100.0 * (di_diff / di_sum)
            dx.fillna(0.0, inplace=True)

            # 5. Calculate ADX
            adx = dx.ewm(alpha=alpha, adjust=False).mean()
            val = float(adx.iloc[-1])

        return [
            IndicatorValue(
                name="ADX",
                value=val,
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={"period": self.period},
            )
        ]


def plus_dm_series(high_diff: pd.Series, low_diff: pd.Series) -> pd.Series:
    """Calculate +DM series."""
    cond = (high_diff > low_diff) & (high_diff > 0)
    return high_diff.where(cond, 0.0)


def minus_dm_series(high_diff: pd.Series, low_diff: pd.Series) -> pd.Series:
    """Calculate -DM series."""
    cond = (low_diff > high_diff) & (low_diff > 0)
    return low_diff.where(cond, 0.0)
