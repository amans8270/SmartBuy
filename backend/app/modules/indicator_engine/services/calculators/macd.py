"""MACD indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class MACDCalculator(BaseCalculator):
    """Calculates Moving Average Convergence Divergence (MACD)."""

    def __init__(
        self, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9
    ) -> None:
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return MACD components for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        macd_val = 0.0
        signal_val = 0.0
        hist_val = 0.0

        if len(df) >= self.slow_period:
            fast_ema = df["close"].ewm(span=self.fast_period, adjust=False).mean()
            slow_ema = df["close"].ewm(span=self.slow_period, adjust=False).mean()

            macd_line = fast_ema - slow_ema
            signal_line = (
                macd_line.ewm(span=self.signal_period, adjust=False).mean()
            )
            histogram = macd_line - signal_line

            macd_val = float(macd_line.iloc[-1])
            signal_val = float(signal_line.iloc[-1])
            hist_val = float(histogram.iloc[-1])

        return [
            IndicatorValue(
                name="MACD",
                value=macd_val,
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "macd_line": macd_val,
                    "signal_line": signal_val,
                    "histogram": hist_val,
                    "fast_period": self.fast_period,
                    "slow_period": self.slow_period,
                    "signal_period": self.signal_period,
                },
            )
        ]
