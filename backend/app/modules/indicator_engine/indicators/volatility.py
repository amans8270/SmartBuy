"""Volatility indicators implementation (ATR, Bollinger Bands, Keltner Channel, Historical Volatility, Realized Volatility, True Range)."""

import pandas as pd
import numpy as np
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.indicator_engine.indicators.trend import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


@IndicatorRegistry.register("ATR", "1.0.0", ["high", "low", "close"], 14, ["1M", "5M", "15M", "DAILY"])
class ATRCalculator(BaseCalculator):
    """Average True Range (ATR) calculator."""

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

        high = df["high"]
        low = df["low"]
        close = df["close"]

        tr = pd.DataFrame(index=df.index)
        tr["h_l"] = high - low
        tr["h_pc"] = (high - close.shift(1)).abs()
        tr["l_pc"] = (low - close.shift(1)).abs()
        tr_series = tr.max(axis=1)
        
        # Wilder's smoothing for ATR
        atr = np.zeros(len(df))
        atr[13] = tr_series.iloc[:14].mean()
        for i in range(14, len(df)):
            atr[i] = (atr[i - 1] * 13 + tr_series.iloc[i]) / 14.0

        val = atr[-1]

        return [
            IndicatorValue(
                name="ATR",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("BollingerBands", "1.0.0", ["close"], 20, ["1M", "5M", "15M", "DAILY"])
class BollingerBandsCalculator(BaseCalculator):
    """Bollinger Bands calculator."""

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

        close = df["close"]
        sma = close.rolling(window=20).mean()
        std = close.rolling(window=20).std()

        upper = sma + 2.0 * std
        lower = sma - 2.0 * std

        val_middle = sma.iloc[-1]
        val_upper = upper.iloc[-1]
        val_lower = lower.iloc[-1]

        return [
            IndicatorValue(
                name="BollingerBands",
                value=float(val_middle),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "upper_band": float(val_upper) if not pd.isna(val_upper) else float(close.iloc[-1]),
                    "middle_band": float(val_middle) if not pd.isna(val_middle) else float(close.iloc[-1]),
                    "lower_band": float(val_lower) if not pd.isna(val_lower) else float(close.iloc[-1]),
                },
            )
        ]


@IndicatorRegistry.register("KeltnerChannel", "1.0.0", ["close"], 20, ["1M", "5M", "15M", "DAILY"], dependencies=["ATR"])
class KeltnerChannelCalculator(BaseCalculator):
    """Keltner Channel calculator utilizing the ATR dependency."""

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

        atr_vals = None
        if calculated_indicators:
            atr_vals = calculated_indicators.get("ATR")

        if atr_vals is not None:
            atr_series = pd.Series(atr_vals)
        else:
            # Recalculate ATR internally
            atr_calc = ATRCalculator()
            atr_res = atr_calc.calculate("ATR", symbol, timeframe, candles)
            # Since ATR returns list of 1 item, let's compute series
            high = df["high"]
            low = df["low"]
            close = df["close"]
            tr = pd.DataFrame(index=df.index)
            tr["h_l"] = high - low
            tr["h_pc"] = (high - close.shift(1)).abs()
            tr["l_pc"] = (low - close.shift(1)).abs()
            tr_series = tr.max(axis=1)
            atr_arr = np.zeros(len(df))
            atr_arr[13] = tr_series.iloc[:14].mean()
            for i in range(14, len(df)):
                atr_arr[i] = (atr_arr[i - 1] * 13 + tr_series.iloc[i]) / 14.0
            atr_series = pd.Series(atr_arr)

        ema_20 = df["close"].ewm(span=20, adjust=False).mean()
        
        # Align series lengths
        val_middle = ema_20.iloc[-1]
        val_atr = atr_series.iloc[-1]

        val_upper = val_middle + 2.0 * val_atr
        val_lower = val_middle - 2.0 * val_atr

        return [
            IndicatorValue(
                name="KeltnerChannel",
                value=float(val_middle),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "upper_channel": float(val_upper),
                    "middle_channel": float(val_middle),
                    "lower_channel": float(val_lower),
                },
            )
        ]


@IndicatorRegistry.register("HistoricalVolatility", "1.0.0", ["close"], 21, ["1M", "5M", "15M", "DAILY"])
class HistoricalVolatilityCalculator(BaseCalculator):
    """Historical Volatility (annualized standard deviation of log returns)."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 21:
            return []

        close = df["close"]
        log_ret = np.log(close / close.shift(1))
        # 20-period standard deviation of log returns, annualized (252 trading days)
        vol = log_ret.rolling(window=20).std() * np.sqrt(252) * 100.0
        val = vol.iloc[-1]

        if pd.isna(val):
            val = 0.0

        return [
            IndicatorValue(
                name="HistoricalVolatility",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("RealizedVolatility", "1.0.0", ["close"], 21, ["1M", "5M", "15M", "DAILY"])
class RealizedVolatilityCalculator(BaseCalculator):
    """Realized Volatility (rolling standard deviation of pct returns)."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 21:
            return []

        close = df["close"]
        returns = close.pct_change()
        real_vol = np.sqrt((returns ** 2).rolling(window=20).sum()) * 100.0
        val = real_vol.iloc[-1]

        if pd.isna(val):
            val = 0.0

        return [
            IndicatorValue(
                name="RealizedVolatility",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("TrueRange", "1.0.0", ["high", "low", "close"], 2, ["1M", "5M", "15M", "DAILY"])
class TrueRangeCalculator(BaseCalculator):
    """True Range calculator."""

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
            # Fallback to high - low
            if len(df) == 1:
                return [
                    IndicatorValue(
                        name="TrueRange",
                        value=float(df["high"].iloc[0] - df["low"].iloc[0]),
                        timestamp=df["timestamp"].iloc[0],
                        symbol=symbol,
                        timeframe=timeframe,
                    )
                ]
            return []

        high = df["high"]
        low = df["low"]
        close = df["close"]

        tr_df = pd.DataFrame(index=df.index)
        tr_df["h_l"] = high - low
        tr_df["h_pc"] = (high - close.shift(1)).abs()
        tr_df["l_pc"] = (low - close.shift(1)).abs()
        tr_series = tr_df.max(axis=1)
        val = tr_series.iloc[-1]

        return [
            IndicatorValue(
                name="TrueRange",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]
