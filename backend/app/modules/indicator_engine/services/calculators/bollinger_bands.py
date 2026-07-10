"""Bollinger Bands indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class BollingerBandsCalculator(BaseCalculator):
    """Calculates Bollinger Bands."""

    def __init__(self, period: int = 20, std_dev: float = 2.0) -> None:
        self.period = period
        self.std_dev = std_dev

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return Bollinger Bands components for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        mid_val = latest_row["close"]
        upper_val = latest_row["close"]
        lower_val = latest_row["close"]
        width_val = 0.0

        if len(df) >= self.period:
            mid = df["close"].rolling(window=self.period).mean()
            std = df["close"].rolling(window=self.period).std()

            upper = mid + self.std_dev * std
            lower = mid - self.std_dev * std
            width = (upper - lower) / mid

            mid_val = float(mid.iloc[-1])
            upper_val = float(upper.iloc[-1])
            lower_val = float(lower.iloc[-1])
            width_val = float(width.iloc[-1])

        return [
            IndicatorValue(
                name="BollingerBands",
                value=mid_val,  # Middle band acts as the main indicator value
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "upper_band": upper_val,
                    "middle_band": mid_val,
                    "lower_band": lower_val,
                    "width": width_val,
                    "period": self.period,
                    "std_dev": self.std_dev,
                },
            )
        ]
