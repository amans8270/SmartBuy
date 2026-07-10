"""VWAP indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class VWAPCalculator(BaseCalculator):
    """Calculates Volume Weighted Average Price (VWAP) daily-anchored."""

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return daily-anchored VWAP value for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        # Convert timestamps to local date for daily anchoring (e.g. Asia/Kolkata date)
        # Using simple timezone date extraction or UTC date
        df["date"] = df["timestamp"].apply(lambda ts: ts.date())

        # Typical price
        df["tp"] = (df["high"] + df["low"] + df["close"]) / 3.0
        df["tp_v"] = df["tp"] * df["volume"]

        # Cumulative sums grouped by date
        df["cum_vol"] = df.groupby("date")["volume"].cumsum()
        df["cum_tp_v"] = df.groupby("date")["tp_v"].cumsum()

        # Calculate VWAP
        df["vwap"] = df.apply(
            lambda r: r["cum_tp_v"] / r["cum_vol"]
            if r["cum_vol"] > 0
            else r["close"],
            axis=1,
        )

        latest_row = df.iloc[-1]
        val = float(latest_row["vwap"])

        return [
            IndicatorValue(
                name="VWAP",
                value=val,
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "cumulative_volume": float(latest_row["cum_vol"]),
                    "cumulative_turnover": float(latest_row["cum_tp_v"]),
                },
            )
        ]
