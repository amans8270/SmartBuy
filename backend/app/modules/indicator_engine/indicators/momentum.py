"""Momentum indicators implementation (RSI, MACD, ROC, CCI, Stochastic RSI, Momentum Oscillator)."""

import pandas as pd
import numpy as np
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.indicator_engine.indicators.trend import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


@IndicatorRegistry.register("RSI", "1.0.0", ["close"], 14, ["1M", "5M", "15M", "DAILY"])
class RSICalculator(BaseCalculator):
    """Relative Strength Index calculator."""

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

        close = df["close"]
        delta = close.diff()
        
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)

        # First gain/loss average (SMA)
        avg_gain = gain.rolling(window=14).mean()
        avg_loss = loss.rolling(window=14).mean()

        # Wilders smoothing
        for i in range(14, len(df)):
            avg_gain.iloc[i] = (avg_gain.iloc[i - 1] * 13 + gain.iloc[i]) / 14.0
            avg_loss.iloc[i] = (avg_loss.iloc[i - 1] * 13 + loss.iloc[i]) / 14.0

        rs = avg_gain / avg_loss
        rsi = 100.0 - (100.0 / (1.0 + rs))
        
        # Fill missing values
        rsi.fillna(50.0, inplace=True)
        val = rsi.iloc[-1]

        return [
            IndicatorValue(
                name="RSI",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("MACD", "1.0.0", ["close"], 26, ["1M", "5M", "15M", "DAILY"], dependencies=["EMA_12", "EMA_26"])
class MACDCalculator(BaseCalculator):
    """Moving Average Convergence Divergence calculator using registry dependencies."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 26:
            return []

        # Pull calculated dependencies
        ema_12_vals = None
        ema_26_vals = None
        if calculated_indicators:
            ema_12_vals = calculated_indicators.get("EMA_12")
            ema_26_vals = calculated_indicators.get("EMA_26")

        if ema_12_vals is not None and ema_26_vals is not None:
            # We align lists to df index
            ema_12_series = pd.Series(ema_12_vals)
            ema_26_series = pd.Series(ema_26_vals)
        else:
            # Fallback to internal calculations
            ema_12_series = df["close"].ewm(span=12, adjust=False).mean()
            ema_26_series = df["close"].ewm(span=26, adjust=False).mean()

        macd_series = ema_12_series - ema_26_series
        signal_series = macd_series.ewm(span=9, adjust=False).mean()
        hist_series = macd_series - signal_series

        val_macd = macd_series.iloc[-1]
        val_signal = signal_series.iloc[-1]
        val_hist = hist_series.iloc[-1]

        return [
            IndicatorValue(
                name="MACD",
                value=float(val_macd),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "macd_line": float(val_macd),
                    "signal_line": float(val_signal),
                    "histogram": float(val_hist),
                },
            )
        ]


@IndicatorRegistry.register("ROC", "1.0.0", ["close"], 14, ["1M", "5M", "15M", "DAILY"])
class ROCCalculator(BaseCalculator):
    """Rate of Change indicator."""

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

        period = 14
        close = df["close"]
        roc_series = ((close - close.shift(period)) / close.shift(period)) * 100.0
        val = roc_series.iloc[-1]

        if pd.isna(val):
            val = 0.0

        return [
            IndicatorValue(
                name="ROC",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("CCI", "1.0.0", ["high", "low", "close"], 20, ["1M", "5M", "15M", "DAILY"])
class CCICalculator(BaseCalculator):
    """Commodity Channel Index calculator."""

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

        period = 20
        typical_price = (df["high"] + df["low"] + df["close"]) / 3.0
        sma_tp = typical_price.rolling(window=period).mean()

        def mean_deviation(series):
            return np.abs(series - series.mean()).mean()

        mad = typical_price.rolling(window=period).apply(mean_deviation, raw=True)
        
        # Avoid division by zero
        cci_series = np.where(mad > 0.0, (typical_price - sma_tp) / (0.015 * mad), 0.0)
        val = cci_series[-1]

        return [
            IndicatorValue(
                name="CCI",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("StochasticRSI", "1.0.0", ["close"], 28, ["1M", "5M", "15M", "DAILY"], dependencies=["RSI"])
class StochasticRSICalculator(BaseCalculator):
    """Stochastic RSI calculator."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 28:
            return []

        rsi_vals = None
        if calculated_indicators:
            rsi_vals = calculated_indicators.get("RSI")

        if rsi_vals is not None:
            rsi_series = pd.Series(rsi_vals)
        else:
            # Recalculate internally
            rsi_calc = RSICalculator()
            rsi_res = rsi_calc.calculate("RSI", symbol, timeframe, candles)
            # Since RSI returns a list with single item, let's compute series
            delta = df["close"].diff()
            gain = delta.where(delta > 0, 0.0)
            loss = -delta.where(delta < 0, 0.0)
            avg_gain = gain.rolling(window=14).mean()
            avg_loss = loss.rolling(window=14).mean()
            for i in range(14, len(df)):
                avg_gain.iloc[i] = (avg_gain.iloc[i - 1] * 13 + gain.iloc[i]) / 14.0
                avg_loss.iloc[i] = (avg_loss.iloc[i - 1] * 13 + loss.iloc[i]) / 14.0
            rs = avg_gain / avg_loss
            rsi_series = 100.0 - (100.0 / (1.0 + rs))

        min_rsi = rsi_series.rolling(window=14).min()
        max_rsi = rsi_series.rolling(window=14).max()
        
        diff = max_rsi - min_rsi
        stoch_rsi = np.where(diff > 0, (rsi_series - min_rsi) / diff, 0.5)
        val = stoch_rsi[-1]

        return [
            IndicatorValue(
                name="StochasticRSI",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]


@IndicatorRegistry.register("MomentumOscillator", "1.0.0", ["close"], 10, ["1M", "5M", "15M", "DAILY"])
class MomentumOscillatorCalculator(BaseCalculator):
    """Momentum Oscillator calculator."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) < 11:
            return []

        period = 10
        close = df["close"]
        mom_series = close - close.shift(period)
        val = mom_series.iloc[-1]

        if pd.isna(val):
            val = 0.0

        return [
            IndicatorValue(
                name="MomentumOscillator",
                value=float(val),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
            )
        ]
