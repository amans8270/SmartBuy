"""Trend indicators implementation (EMA, SMA, VWAP, Anchored VWAP, SuperTrend, Ichimoku)."""

from datetime import datetime, UTC
import numpy as np
import pandas as pd
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.market_data.domain.entities import Candle


class BaseCalculator:
    """Helper base class for calculations."""

    def _candles_to_df(self, candles: list[Candle]) -> pd.DataFrame:
        """Convert list of Candle domain entities to a sorted DataFrame."""
        if not candles:
            return pd.DataFrame(
                columns=["timestamp", "open", "high", "low", "close", "volume", "oi"]
            )
        data = [
            {
                "timestamp": c.timestamp,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
                "oi": c.oi if c.oi is not None else 0,
            }
            for c in candles
        ]
        df = pd.DataFrame(data)
        df.sort_values("timestamp", inplace=True)
        df.reset_index(drop=True, inplace=True)
        return df


@IndicatorRegistry.register("EMA_9", "1.0.0", ["close"], 9, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("EMA_12", "1.0.0", ["close"], 12, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("EMA_20", "1.0.0", ["close"], 20, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("EMA_26", "1.0.0", ["close"], 26, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("EMA_50", "1.0.0", ["close"], 50, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("EMA_100", "1.0.0", ["close"], 100, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("EMA_200", "1.0.0", ["close"], 200, ["1M", "5M", "15M", "DAILY"])
class EMACalculator(BaseCalculator):
    """Exponential Moving Average calculator."""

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

        period = int(name.split("_")[1])
        ema_series = df["close"].ewm(span=period, adjust=False).mean()
        val = ema_series.iloc[-1]
        
        # Check for NaN
        if pd.isna(val):
            val = float(df["close"].iloc[-1])

        return [
            IndicatorValue(
                name=name,
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("SMA_20", "1.0.0", ["close"], 20, ["1M", "5M", "15M", "DAILY"])
@IndicatorRegistry.register("SMA_50", "1.0.0", ["close"], 50, ["1M", "5M", "15M", "DAILY"])
class SMACalculator(BaseCalculator):
    """Simple Moving Average calculator."""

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

        period = int(name.split("_")[1])
        sma_series = df["close"].rolling(window=period).mean()
        val = sma_series.iloc[-1]

        if pd.isna(val):
            val = float(df["close"].iloc[-1])

        return [
            IndicatorValue(
                name=name,
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("VWAP", "1.0.0", ["high", "low", "close", "volume"], 1, ["1M", "5M", "15M", "DAILY"])
class VWAPCalculator(BaseCalculator):
    """Volume Weighted Average Price calculator."""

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

        typical_price = (df["high"] + df["low"] + df["close"]) / 3.0
        cum_volume = df["volume"].cumsum()
        cum_tp_vol = (typical_price * df["volume"]).cumsum()
        
        # Prevent division by zero
        vwap_series = np.where(cum_volume > 0, cum_tp_vol / cum_volume, typical_price)
        val = vwap_series[-1]

        return [
            IndicatorValue(
                name=name,
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("Anchored_VWAP", "1.0.0", ["high", "low", "close", "volume"], 1, ["1M", "5M", "15M", "DAILY"])
class AnchoredVWAPCalculator(BaseCalculator):
    """Volume Weighted Average Price anchored to a specific window/timestamp."""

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

        # Default anchor is the start of the current session or 20 bars back
        anchor_idx = max(0, len(df) - 20)
        df_anchored = df.iloc[anchor_idx:]

        typical_price = (df_anchored["high"] + df_anchored["low"] + df_anchored["close"]) / 3.0
        cum_volume = df_anchored["volume"].cumsum()
        cum_tp_vol = (typical_price * df_anchored["volume"]).cumsum()

        vwap_series = np.where(cum_volume > 0, cum_tp_vol / cum_volume, typical_price)
        val = vwap_series[-1]

        return [
            IndicatorValue(
                name=name,
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("SuperTrend", "1.0.0", ["high", "low", "close"], 14, ["1M", "5M", "15M", "DAILY"])
class SuperTrendCalculator(BaseCalculator):
    """SuperTrend indicator calculating trend lines and direction."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 14:
            return []

        period = 10
        multiplier = 3.0

        # Calculate True Range and ATR
        high = df["high"]
        low = df["low"]
        close = df["close"]
        
        tr = pd.DataFrame(index=df.index)
        tr["h_l"] = high - low
        tr["h_pc"] = (high - close.shift(1)).abs()
        tr["l_pc"] = (low - close.shift(1)).abs()
        tr_series = tr.max(axis=1)
        atr = tr_series.rolling(window=period).mean()
        atr.bfill(inplace=True)

        hl2 = (high + low) / 2.0
        basic_upperband = hl2 + multiplier * atr
        basic_lowerband = hl2 - multiplier * atr

        final_upperband = np.zeros(len(df))
        final_lowerband = np.zeros(len(df))
        supertrend = np.zeros(len(df))
        direction = np.zeros(len(df))  # 1 = Bullish, -1 = Bearish

        for i in range(len(df)):
            if i == 0:
                final_upperband[i] = basic_upperband.iloc[i]
                final_lowerband[i] = basic_lowerband.iloc[i]
                direction[i] = 1
                supertrend[i] = final_lowerband[i]
            else:
                # Upper band
                if basic_upperband.iloc[i] < final_upperband[i - 1] or close.iloc[i - 1] > final_upperband[i - 1]:
                    final_upperband[i] = basic_upperband.iloc[i]
                else:
                    final_upperband[i] = final_upperband[i - 1]

                # Lower band
                if basic_lowerband.iloc[i] > final_lowerband[i - 1] or close.iloc[i - 1] < final_lowerband[i - 1]:
                    final_lowerband[i] = basic_lowerband.iloc[i]
                else:
                    final_lowerband[i] = final_lowerband[i - 1]

                # Direction
                if direction[i - 1] == 1:
                    if close.iloc[i] < final_lowerband[i]:
                        direction[i] = -1
                        supertrend[i] = final_upperband[i]
                    else:
                        direction[i] = 1
                        supertrend[i] = final_lowerband[i]
                else:
                    if close.iloc[i] > final_upperband[i]:
                        direction[i] = 1
                        supertrend[i] = final_lowerband[i]
                    else:
                        direction[i] = -1
                        supertrend[i] = final_upperband[i]

        return [
            IndicatorValue(
                name="SuperTrend",
                value=float(supertrend[-1]),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "trend_direction": "bullish" if direction[-1] == 1 else "bearish",
                    "direction_int": int(direction[-1]),
                },
            )
        ]


@IndicatorRegistry.register("Ichimoku", "1.0.0", ["high", "low", "close"], 52, ["1M", "5M", "15M", "DAILY"])
class IchimokuCalculator(BaseCalculator):
    """Ichimoku Cloud components calculator."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 52:
            return []

        high = df["high"]
        low = df["low"]
        close = df["close"]

        # Tenkan-sen (Conversion Line): (9-period high + 9-period low)/2
        tenkan_high = high.rolling(window=9).max()
        tenkan_low = low.rolling(window=9).min()
        tenkan = (tenkan_high + tenkan_low) / 2.0

        # Kijun-sen (Base Line): (26-period high + 26-period low)/2
        kijun_high = high.rolling(window=26).max()
        kijun_low = low.rolling(window=26).min()
        kijun = (kijun_high + kijun_low) / 2.0

        # Senkou Span A (Leading Span A): (Conversion Line + Base Line)/2
        senkou_a = (tenkan + kijun) / 2.0

        # Senkou Span B (Leading Span B): (52-period high + 52-period low)/2
        span_b_high = high.rolling(window=52).max()
        span_b_low = low.rolling(window=52).min()
        senkou_b = (span_b_high + span_b_low) / 2.0

        # Note: Senkou Span A and B are shifted 26 periods ahead, and Chikou is shifted 26 periods behind in standard plotting.
        # We store the raw unshifted values for the current timestamp.
        
        val_tenkan = tenkan.iloc[-1]
        val_kijun = kijun.iloc[-1]
        val_senkou_a = senkou_a.iloc[-1]
        val_senkou_b = senkou_b.iloc[-1]
        val_chikou = close.iloc[-1]  # Raw Chikou value at current bar

        return [
            IndicatorValue(
                name="Ichimoku",
                value=float(val_tenkan),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "tenkan": float(val_tenkan),
                    "kijun": float(val_kijun),
                    "senkou_a": float(val_senkou_a) if not pd.isna(val_senkou_a) else float(val_tenkan),
                    "senkou_b": float(val_senkou_b) if not pd.isna(val_senkou_b) else float(val_tenkan),
                    "chikou": float(val_chikou),
                },
            )
        ]
