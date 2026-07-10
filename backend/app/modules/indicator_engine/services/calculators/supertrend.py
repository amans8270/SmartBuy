"""SuperTrend indicator calculator."""

import pandas as pd

from backend.app.modules.indicator_engine.domain.entities import IndicatorValue
from backend.app.modules.indicator_engine.services.calculators.base import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


class SuperTrendCalculator(BaseCalculator):
    """Calculates SuperTrend indicator."""

    def __init__(self, period: int = 10, multiplier: float = 3.0) -> None:
        self.period = period
        self.multiplier = multiplier

    def calculate(
        self, symbol: str, timeframe: str, candles: list[Candle]
    ) -> list[IndicatorValue]:
        """Return SuperTrend value and direction for the latest candle."""
        df = self._candles_to_df(candles)
        if df.empty:
            return []

        latest_row = df.iloc[-1]
        supertrend_val = latest_row["close"]
        direction = "Bullish"

        if len(df) >= self.period:
            # 1. Calculate ATR
            high_low = df["high"] - df["low"]
            high_close = (df["high"] - df["close"].shift(1)).abs()
            low_close = (df["low"] - df["close"].shift(1)).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]

            atr = tr.ewm(alpha=1.0 / self.period, adjust=False).mean()

            # 2. Calculate basic bands
            hl2 = (df["high"] + df["low"]) / 2.0
            basic_ub = hl2 + self.multiplier * atr
            basic_lb = hl2 - self.multiplier * atr

            # 3. Calculate final bands and SuperTrend in a loop
            final_ub = [0.0] * len(df)
            final_lb = [0.0] * len(df)
            supertrend = [0.0] * len(df)
            trend = [1] * len(df)  # 1 for bullish, -1 for bearish

            for i in range(len(df)):
                if i == 0:
                    final_ub[i] = basic_ub.iloc[i]
                    final_lb[i] = basic_lb.iloc[i]
                    supertrend[i] = final_ub[i]
                    trend[i] = -1
                    continue

                close_prev = df["close"].iloc[i - 1]

                # Final Upper Band
                if (
                    basic_ub.iloc[i] < final_ub[i - 1]
                    or close_prev > final_ub[i - 1]
                ):
                    final_ub[i] = basic_ub.iloc[i]
                else:
                    final_ub[i] = final_ub[i - 1]

                # Final Lower Band
                if (
                    basic_lb.iloc[i] > final_lb[i - 1]
                    or close_prev < final_lb[i - 1]
                ):
                    final_lb[i] = basic_lb.iloc[i]
                else:
                    final_lb[i] = final_lb[i - 1]

                # Supertrend and Trend Direction
                if trend[i - 1] == 1:
                    if df["close"].iloc[i] < final_lb[i]:
                        trend[i] = -1
                        supertrend[i] = final_ub[i]
                    else:
                        trend[i] = 1
                        supertrend[i] = final_lb[i]
                else:
                    if df["close"].iloc[i] > final_ub[i]:
                        trend[i] = 1
                        supertrend[i] = final_lb[i]
                    else:
                        trend[i] = -1
                        supertrend[i] = final_ub[i]

            supertrend_val = float(supertrend[-1])
            direction = "Bullish" if trend[-1] == 1 else "Bearish"

        return [
            IndicatorValue(
                name="SuperTrend",
                value=supertrend_val,
                timestamp=latest_row["timestamp"],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "trend_direction": direction,
                    "period": self.period,
                    "multiplier": self.multiplier,
                },
            )
        ]
