"""Volume indicators implementation (OBV, Relative Volume, Volume MA, Volume Delta, Accumulation Distribution, MFI)."""

import pandas as pd
import numpy as np
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.indicator_engine.indicators.trend import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


@IndicatorRegistry.register("OBV", "1.0.0", ["close", "volume"], 2, ["1M", "5M", "15M", "DAILY"])
class OBVCalculator(BaseCalculator):
    """On-Balance Volume calculator."""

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

        close = df["close"]
        volume = df["volume"]
        
        obv = np.zeros(len(df))
        obv[0] = volume.iloc[0]

        for i in range(1, len(df)):
            if close.iloc[i] > close.iloc[i - 1]:
                obv[i] = obv[i - 1] + volume.iloc[i]
            elif close.iloc[i] < close.iloc[i - 1]:
                obv[i] = obv[i - 1] - volume.iloc[i]
            else:
                obv[i] = obv[i - 1]

        val = obv[-1]

        return [
            IndicatorValue(
                name="OBV",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("RelativeVolume", "1.0.0", ["volume"], 20, ["1M", "5M", "15M", "DAILY"])
class RelativeVolumeCalculator(BaseCalculator):
    """Relative Volume (ratio of current volume to 20-period average volume)."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 20:
            return []

        vol = df["volume"]
        vol_ma = vol.rolling(window=20).mean()
        
        avg_vol = vol_ma.iloc[-1]
        cur_vol = vol.iloc[-1]
        
        # Avoid division by zero
        val = cur_vol / avg_vol if avg_vol > 0 else 1.0

        return [
            IndicatorValue(
                name="RelativeVolume",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("VolumeMA", "1.0.0", ["volume"], 20, ["1M", "5M", "15M", "DAILY"])
class VolumeMACalculator(BaseCalculator):
    """Volume Moving Average calculator."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 20:
            return []

        vol_ma = df["volume"].rolling(window=20).mean()
        val = vol_ma.iloc[-1]

        return [
            IndicatorValue(
                name="VolumeMA",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("VolumeDelta", "1.0.0", ["volume"], 2, ["1M", "5M", "15M", "DAILY"])
class VolumeDeltaCalculator(BaseCalculator):
    """Volume Delta (change in volume compared to previous bar)."""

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

        vol = df["volume"]
        val = vol.iloc[-1] - vol.iloc[-2]

        return [
            IndicatorValue(
                name="VolumeDelta",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("AccumulationDistribution", "1.0.0", ["high", "low", "close", "volume"], 1, ["1M", "5M", "15M", "DAILY"])
class AccumulationDistributionCalculator(BaseCalculator):
    """Accumulation/Distribution Line (ADL) calculator."""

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

        high = df["high"]
        low = df["low"]
        close = df["close"]
        vol = df["volume"]

        diff = high - low
        # Money Flow Multiplier
        mfm = np.where(diff > 0, ((close - low) - (high - close)) / diff, 0.0)
        mfv = mfm * vol
        adl = mfv.cumsum()
        val = adl.iloc[-1]

        return [
            IndicatorValue(
                name="AccumulationDistribution",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("MFI", "1.0.0", ["high", "low", "close", "volume"], 14, ["1M", "5M", "15M", "DAILY"])
class MFICalculator(BaseCalculator):
    """Money Flow Index (MFI) calculator."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 15:
            return []

        typical_price = (df["high"] + df["low"] + df["close"]) / 3.0
        raw_money_flow = typical_price * df["volume"]

        price_diff = typical_price.diff()
        
        pos_flow = np.where(price_diff > 0, raw_money_flow, 0.0)
        neg_flow = np.where(price_diff < 0, raw_money_flow, 0.0)

        pos_sum = pd.Series(pos_flow).rolling(window=14).sum()
        neg_sum = pd.Series(neg_flow).rolling(window=14).sum()

        # Prevent division by zero
        mfr = np.where(neg_sum > 0, pos_sum / neg_sum, 100.0)
        mfi = 100.0 - (100.0 / (1.0 + mfr))
        
        val = pd.Series(mfi).iloc[-1]

        return [
            IndicatorValue(
                name="MFI",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]
