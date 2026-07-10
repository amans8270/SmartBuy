"""ATR indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class ATRCalculator(BaseCalculator):
    """Calculates Average True Range (ATR)."""

    def __init__(self, period: int = 14) -> None:
        self.period = period

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return ATR value for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        val = 0.0

        if len(df) >= 2:
            high_low = df["high"] - df["low"]
            high_close = (df["high"] - df["close"].shift(1)).abs()
            low_close = (df["low"] - df["close"].shift(1)).abs()

            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            # Seed the first value of TR
            tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]

            # Wilder's smoothing for ATR: alpha = 1 / period
            atr = tr.ewm(alpha=1.0 / self.period, adjust=False).mean()
            val = float(atr.iloc[-1])
        elif len(df) == 1:
            val = float(df["high"].iloc[0] - df["low"].iloc[0])

        return [
            IndicatorValue(
                name="ATR",
                value=val,
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={"period": self.period},
            )
        ]
