"""Volume indicators calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class VolumeIndicatorCalculator(BaseCalculator):
    """Calculates Volume Moving Average and Volume Ratio."""

    def __init__(self, period: int = 20) -> None:
        self.period = period

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return volume indicator values for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        vol_ma_val = float(latest_row["volume"])
        vol_ratio_val = 1.0

        if len(df) >= self.period:
            vol_ma = df["volume"].rolling(window=self.period).mean()
            vol_ratio = df["volume"] / vol_ma

            vol_ma_val = float(vol_ma.iloc[-1])
            vol_ratio_val = (
                float(vol_ratio.iloc[-1]) if vol_ma_val > 0 else 1.0
            )

        return [
            IndicatorValue(
                name="Volume",
                value=vol_ratio_val,  # Volume ratio acts as the main indicator value
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "volume_ma": vol_ma_val,
                    "volume_ratio": vol_ratio_val,
                    "period": self.period,
                },
            )
        ]
