"""RSI indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class RSICalculator(BaseCalculator):
    """Calculates Relative Strength Index (RSI) Wilder's smoothed."""

    def __init__(self, period: int = 14) -> None:
        self.period = period

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return RSI value for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        val = 50.0  # Default neutral value if not enough bars

        if len(df) > self.period:
            delta = df["close"].diff()
            gain = delta.clip(lower=0)
            loss = -delta.clip(upper=0)

            # Wilder's EMA: alpha = 1 / period
            avg_gain = gain.ewm(alpha=1.0 / self.period, adjust=False).mean()
            avg_loss = loss.ewm(alpha=1.0 / self.period, adjust=False).mean()

            rs = avg_gain / avg_loss
            rsi = 100.0 - (100.0 / (1.0 + rs))

            # Handle division by zero
            rsi.fillna(50.0, inplace=True)
            val = float(rsi.iloc[-1])

        return [
            IndicatorValue(
                name="RSI",
                value=val,
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={"period": self.period},
            )
        ]
