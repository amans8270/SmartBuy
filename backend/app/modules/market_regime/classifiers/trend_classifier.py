"""Trend Classifier for Market Regime Engine."""

import pandas as pd
from typing import List

from backend.app.modules.market_regime.domain.enums import MarketRegime, TrendStrength
from backend.app.modules.market_regime.domain.entities import RegimeContext, ClassifierResult
from backend.app.modules.market_regime.domain.exceptions import ClassificationException


class TrendClassifier:
    """Classifies the market trend (bullish, bearish, or range-bound) and trend strength."""

    def classify(self, context: RegimeContext) -> ClassifierResult:
        """Analyze EMA alignment, ADX, VWAP, SuperTrend and swing structure to classify trend."""
        try:
            if not context.candles:
                raise ClassificationException("No candles provided for trend classification")

            # Convert candles to pandas DataFrame for calculations
            df = pd.DataFrame([
                {
                    "open": c.open,
                    "high": c.high,
                    "low": c.low,
                    "close": c.close,
                    "volume": c.volume,
                    "timestamp": c.timestamp,
                }
                for c in context.candles
            ])
            df = df.sort_values("timestamp").reset_index(drop=True)

            if len(df) < 20:
                return ClassifierResult(
                    predicted_regime=MarketRegime.RANGE_BOUND,
                    confidence=50.0,
                    signals={"trend_strength": TrendStrength.NONE, "reason": "Insufficient candles"}
                )

            close = df["close"]

            # Calculate EMAs if not present in indicator_set
            ema9 = close.ewm(span=9, adjust=False).mean()
            ema20 = close.ewm(span=20, adjust=False).mean()
            ema50 = close.ewm(span=50, adjust=False).mean()
            ema200 = close.ewm(span=200, adjust=False).mean() if len(close) >= 200 else close.ewm(span=len(close), adjust=False).mean()

            # ADX Calculation
            high_diff = df["high"] - df["high"].shift(1)
            low_diff = df["low"].shift(1) - df["low"]
            plus_dm = high_diff.where((high_diff > low_diff) & (high_diff > 0), 0.0)
            minus_dm = low_diff.where((low_diff > high_diff) & (low_diff > 0), 0.0)

            high_low = df["high"] - df["low"]
            high_close = (df["high"] - df["close"].shift(1)).abs()
            low_close = (df["low"] - df["close"].shift(1)).abs()
            
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]

            tr_smoothed = tr.ewm(alpha=1.0 / 14, adjust=False).mean()
            plus_dm_smoothed = plus_dm.ewm(alpha=1.0 / 14, adjust=False).mean()
            minus_dm_smoothed = minus_dm.ewm(alpha=1.0 / 14, adjust=False).mean()

            plus_di = 100.0 * (plus_dm_smoothed / tr_smoothed).fillna(0.0)
            minus_di = 100.0 * (minus_dm_smoothed / tr_smoothed).fillna(0.0)
            di_sum = plus_di + minus_di
            di_diff = (plus_di - minus_di).abs()
            dx = 100.0 * (di_diff / di_sum).fillna(0.0)
            adx = dx.ewm(alpha=1.0 / 14, adjust=False).mean()

            # Latest values
            last_close = float(close.iloc[-1])
            last_ema9 = float(ema9.iloc[-1])
            last_ema20 = float(ema20.iloc[-1])
            last_ema50 = float(ema50.iloc[-1])
            last_ema200 = float(ema200.iloc[-1])
            last_adx = float(adx.iloc[-1])

            # Get indicators from indicator_set if available, else use fallback
            ind_trend = context.indicator_set.trend
            vwap = ind_trend.vwap if ind_trend.vwap is not None else last_ema20
            supertrend_dir = ind_trend.supertrend_direction if ind_trend.supertrend_direction is not None else (1 if last_close > last_ema20 else -1)

            # Determine EMA alignment
            bullish_alignment = last_ema9 > last_ema20 > last_ema50 > last_ema200
            bearish_alignment = last_ema9 < last_ema20 < last_ema50 < last_ema200

            # Determine Trend Strength
            if last_adx > 25:
                trend_strength = TrendStrength.STRONG
            elif last_adx > 20:
                trend_strength = TrendStrength.MODERATE
            elif last_adx > 15:
                trend_strength = TrendStrength.WEAK
            else:
                trend_strength = TrendStrength.NONE

            # Classify Regime
            confidence = float(min(100.0, max(0.0, last_adx * 2.0)))
            if bullish_alignment and last_close > vwap and supertrend_dir == 1:
                predicted_regime = MarketRegime.TRENDING_BULLISH
                confidence = float(min(100.0, max(50.0, confidence + 20.0)))
            elif bearish_alignment and last_close < vwap and supertrend_dir == -1:
                predicted_regime = MarketRegime.TRENDING_BEARISH
                confidence = float(min(100.0, max(50.0, confidence + 20.0)))
            else:
                if last_close > last_ema50 and supertrend_dir == 1:
                    predicted_regime = MarketRegime.TRENDING_BULLISH
                    confidence = float(min(100.0, max(40.0, confidence)))
                elif last_close < last_ema50 and supertrend_dir == -1:
                    predicted_regime = MarketRegime.TRENDING_BEARISH
                    confidence = float(min(100.0, max(40.0, confidence)))
                else:
                    predicted_regime = MarketRegime.RANGE_BOUND
                    confidence = float(min(100.0, max(30.0, 100.0 - last_adx * 2.0)))

            signals = {
                "ema_aligned": bullish_alignment or bearish_alignment,
                "adx_value": last_adx,
                "vwap_position": "ABOVE" if last_close > vwap else "BELOW",
                "supertrend_direction": supertrend_dir,
                "trend_strength": trend_strength,
                "last_close": last_close,
                "last_ema9": last_ema9,
                "last_ema20": last_ema20,
                "last_ema50": last_ema50,
                "last_ema200": last_ema200,
            }

            return ClassifierResult(
                predicted_regime=predicted_regime,
                confidence=confidence,
                signals=signals,
            )

        except Exception as exc:
            raise ClassificationException(f"TrendClassifier failed: {exc}") from exc
