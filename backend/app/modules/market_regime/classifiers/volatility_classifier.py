"""Volatility Classifier for Market Regime Engine."""

import pandas as pd
import numpy as np
from typing import Optional

from backend.app.modules.market_regime.domain.enums import MarketRegime, VolatilityLevel
from backend.app.modules.market_regime.domain.entities import RegimeContext, ClassifierResult
from backend.app.modules.market_regime.domain.exceptions import ClassificationException


class VolatilityClassifier:
    """Classifies the volatility of the market and returns a suggested regime or volatility state."""

    def classify(self, context: RegimeContext) -> ClassifierResult:
        """Analyze ATR, Bollinger Bands width, Keltner Channels width, and historical volatility."""
        try:
            if not context.candles:
                raise ClassificationException("No candles provided for volatility classification")

            df = pd.DataFrame([
                {
                    "open": c.open,
                    "high": c.high,
                    "low": c.low,
                    "close": c.close,
                    "timestamp": c.timestamp,
                }
                for c in context.candles
            ])
            df = df.sort_values("timestamp").reset_index(drop=True)

            if len(df) < 20:
                return ClassifierResult(
                    predicted_regime=None,
                    confidence=50.0,
                    signals={"level": VolatilityLevel.NORMAL, "reason": "Insufficient candles"}
                )

            close = df["close"]

            # Compute True Range and ATR
            high_low = df["high"] - df["low"]
            high_close = (df["high"] - df["close"].shift(1)).abs()
            low_close = (df["low"] - df["close"].shift(1)).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]

            atr = tr.ewm(alpha=1.0 / 14, adjust=False).mean()
            atr_20_avg = atr.rolling(window=20).mean()

            # Bollinger Width
            bb_mid = close.rolling(20).mean()
            bb_std = close.rolling(20).std()
            bb_width = (4 * bb_std) / bb_mid

            last_atr = float(atr.iloc[-1])
            last_atr_avg = float(atr_20_avg.iloc[-1]) if not pd.isna(atr_20_avg.iloc[-1]) else last_atr
            last_bb_width = float(bb_width.iloc[-1]) if not pd.isna(bb_width.iloc[-1]) else 0.02

            # Historical Volatility (annualized std of returns over 20 periods)
            log_returns = np.log(close / close.shift(1))
            hist_vol = log_returns.rolling(20).std() * np.sqrt(252 * 375)  # Intraday minutes scaling factor
            last_hist_vol = float(hist_vol.iloc[-1]) if not pd.isna(hist_vol.iloc[-1]) else 0.0

            # Override with indicator_set values if available
            ind_vol = context.indicator_set.volatility
            if ind_vol.atr is not None:
                last_atr = ind_vol.atr
            if ind_vol.historical_volatility is not None:
                last_hist_vol = ind_vol.historical_volatility

            atr_ratio = last_atr / last_atr_avg if last_atr_avg > 0 else 1.0

            # Classification rules
            predicted_regime: Optional[MarketRegime] = None
            if atr_ratio > 2.0 or last_bb_width > 0.08:
                level = VolatilityLevel.VERY_HIGH
                predicted_regime = MarketRegime.HIGH_VOLATILITY
                confidence = float(min(100.0, 50.0 + (atr_ratio - 2.0) * 20.0))
            elif atr_ratio > 1.3 or last_bb_width > 0.05:
                level = VolatilityLevel.HIGH
                predicted_regime = MarketRegime.HIGH_VOLATILITY
                confidence = float(min(100.0, 50.0 + (atr_ratio - 1.3) * 30.0))
            elif atr_ratio < 0.5 or last_bb_width < 0.01:
                level = VolatilityLevel.VERY_LOW
                predicted_regime = MarketRegime.LOW_VOLATILITY
                confidence = float(min(100.0, 50.0 + (0.5 - atr_ratio) * 40.0))
            elif atr_ratio < 0.85 or last_bb_width < 0.02:
                level = VolatilityLevel.LOW
                predicted_regime = MarketRegime.LOW_VOLATILITY
                confidence = float(min(100.0, 50.0 + (0.85 - atr_ratio) * 20.0))
            else:
                level = VolatilityLevel.NORMAL
                predicted_regime = None
                confidence = 50.0

            signals = {
                "atr_value": last_atr,
                "atr_ratio": atr_ratio,
                "historical_volatility": last_hist_vol,
                "bollinger_width": last_bb_width,
                "keltner_width": last_atr * 2.0,  # Fallback approximation
                "level": level,
            }

            return ClassifierResult(
                predicted_regime=predicted_regime,
                confidence=confidence,
                signals=signals,
            )

        except Exception as exc:
            raise ClassificationException(f"VolatilityClassifier failed: {exc}") from exc
