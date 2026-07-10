"""EMA indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class EMACalculator(BaseCalculator):
    """Calculates Exponential Moving Average (EMA) values."""

    def __init__(self, periods: list[int] | None = None) -> None:
        self.periods = periods or [9, 20, 50, 200]

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return EMA values for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        results = []

        for period in self.periods:
            if len(df) >= 1:
                ema_series = df["close"].ewm(span=period, adjust=False).mean()
                val = float(ema_series.iloc[-1])
            else:
                val = float(latest_row["close"])

            results.append(
                IndicatorValue(
                    name=f"EMA_{period}",
                    value=val,
                    timestamp=latest_row["timestamp"],
                    symbol=symbol,
                    timeframe=timeframe,
                    metadata={"period": period},
                )
            )

        return results
