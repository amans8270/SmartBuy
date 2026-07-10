"""Market Structure indicators implementation (Swing High/Low, Support/Resistance, Pivot Points, Prev High/Low, Range Width, Opening Range)."""

import pandas as pd
import numpy as np
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.indicator_engine.indicators.trend import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


@IndicatorRegistry.register("SwingHigh", "1.0.0", ["high"], 5, ["1M", "5M", "15M", "DAILY"])
class SwingHighCalculator(BaseCalculator):
    """Latest confirmed Swing High calculator."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 5:
            return []

        high = df["high"]
        # Find latest index i where high[i] > high[i-1], high[i-2], high[i+1], high[i+2]
        swing_high = None
        swing_time = None
        for i in range(len(df) - 3, 1, -1):
            if (high.iloc[i] > high.iloc[i - 1] and 
                high.iloc[i] > high.iloc[i - 2] and 
                high.iloc[i] > high.iloc[i + 1] and 
                high.iloc[i] > high.iloc[i + 2]):
                swing_high = high.iloc[i]
                swing_time = df["timestamp"].iloc[i]
                break

        if swing_high is None:
            swing_high = float(high.max())
            swing_time = df["timestamp"].iloc[high.idxmax()]

        return [
            IndicatorValue(
                name="SwingHigh",
                value=float(swing_high),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={"swing_timestamp": swing_time.isoformat()},
            )
        ]


@IndicatorRegistry.register("SwingLow", "1.0.0", ["low"], 5, ["1M", "5M", "15M", "DAILY"])
class SwingLowCalculator(BaseCalculator):
    """Latest confirmed Swing Low calculator."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 5:
            return []

        low = df["low"]
        swing_low = None
        swing_time = None
        for i in range(len(df) - 3, 1, -1):
            if (low.iloc[i] < low.iloc[i - 1] and 
                low.iloc[i] < low.iloc[i - 2] and 
                low.iloc[i] < low.iloc[i + 1] and 
                low.iloc[i] < low.iloc[i + 2]):
                swing_low = low.iloc[i]
                swing_time = df["timestamp"].iloc[i]
                break

        if swing_low is None:
            swing_low = float(low.min())
            swing_time = df["timestamp"].iloc[low.idxmin()]

        return [
            IndicatorValue(
                name="SwingLow",
                value=float(swing_low),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={"swing_timestamp": swing_time.isoformat()},
            )
        ]


@IndicatorRegistry.register("Support", "1.0.0", ["low"], 5, ["1M", "5M", "15M", "DAILY"], dependencies=["SwingLow"])
@IndicatorRegistry.register("Resistance", "1.0.0", ["high"], 5, ["1M", "5M", "15M", "DAILY"], dependencies=["SwingHigh"])
class SupportResistanceCalculator(BaseCalculator):
    """Support and Resistance calculator mapping to SwingLow and SwingHigh."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 5:
            return []

        # Pull dependencies if available, otherwise calculate directly
        if name == "Support":
            swing_low_val = None
            if calculated_indicators:
                swing_low_val = calculated_indicators.get("SwingLow")
            if swing_low_val is not None:
                val = swing_low_val[-1]
            else:
                low_calc = SwingLowCalculator()
                val = low_calc.calculate("SwingLow", symbol, timeframe, candles)[0].value
        else:
            swing_high_val = None
            if calculated_indicators:
                swing_high_val = calculated_indicators.get("SwingHigh")
            if swing_high_val is not None:
                val = swing_high_val[-1]
            else:
                high_calc = SwingHighCalculator()
                val = high_calc.calculate("SwingHigh", symbol, timeframe, candles)[0].value

        return [
            IndicatorValue(
                name=name,
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("PivotPoints", "1.0.0", ["high", "low", "close"], 2, ["1M", "5M", "15M", "DAILY"])
class PivotPointsCalculator(BaseCalculator):
    """Floor Pivot Points calculator using previous bar data."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 2:
            return []

        prev_high = df["high"].iloc[-2]
        prev_low = df["low"].iloc[-2]
        prev_close = df["close"].iloc[-2]

        pp = (prev_high + prev_low + prev_close) / 3.0
        r1 = (2.0 * pp) - prev_low
        s1 = (2.0 * pp) - prev_high
        r2 = pp + (prev_high - prev_low)
        s2 = pp - (prev_high - prev_low)

        return [
            IndicatorValue(
                name="PivotPoints",
                value=float(pp),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "pp": float(pp),
                    "r1": float(r1),
                    "s1": float(s1),
                    "r2": float(r2),
                    "s2": float(s2),
                },
            )
        ]


@IndicatorRegistry.register("PreviousHigh", "1.0.0", ["high"], 2, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("PreviousLow", "1.0.0", ["low"], 2, ["1M", "5M", "15M", "DAILY"])
class PreviousHighLowCalculator(BaseCalculator):
    """Previous bar high/low values."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 2:
            return []

        col = "high" if name == "PreviousHigh" else "low"
        val = df[col].iloc[-2]

        return [
            IndicatorValue(
                name=name,
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("RangeWidth", "1.0.0", ["high", "low"], 1, ["1M", "5M", "15M", "DAILY"])
class RangeWidthCalculator(BaseCalculator):
    """Range Width (High - Low) of the current bar."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) == 0:
            return []

        high = df["high"].iloc[-1]
        low = df["low"].iloc[-1]
        val = high - low

        return [
            IndicatorValue(
                name="RangeWidth",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("OpeningRange", "1.0.0", ["high", "low"], 5, ["1M", "5M", "15M", "DAILY"])
class OpeningRangeCalculator(BaseCalculator):
    """Opening Range (High and Low of the first 15 minutes of the session)."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) == 0:
            return []

        # Find the start of the current day
        last_date = df["timestamp"].iloc[-1].date()
        df_today = df[df["timestamp"].apply(lambda ts: ts.date() == last_date)]

        if len(df_today) == 0:
            df_today = df.iloc[-5:]

        # Intraday: find the first 15 mins candles
        # If timeframe is 1M, take the first 15 rows. If 5M, first 3 rows. If 15M, first row.
        if timeframe == "1M":
            df_opening = df_today.iloc[:15]
        elif timeframe == "5M":
            df_opening = df_today.iloc[:3]
        else:
            df_opening = df_today.iloc[:1]

        op_high = df_opening["high"].max()
        op_low = df_opening["low"].min()
        val = op_high - op_low

        return [
            IndicatorValue(
                name="OpeningRange",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "opening_high": float(op_high),
                    "opening_low": float(op_low),
                },
            )
        ]
