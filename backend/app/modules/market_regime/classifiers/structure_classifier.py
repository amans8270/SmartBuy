"""Structure Classifier for Market Regime Engine."""

import pandas as pd
from typing import List, Optional

from backend.app.modules.market_regime.domain.enums import MarketRegime, MarketStructure
from backend.app.modules.market_regime.domain.entities import RegimeContext, ClassifierResult
from backend.app.modules.market_regime.domain.exceptions import ClassificationException


class StructureClassifier:
    """Detects market microstructure patterns, including HH/LL, BOS, CHOCH, and Compression."""

    def classify(self, context: RegimeContext) -> ClassifierResult:
        """Analyze swing structure to detect CHOCH, BOS, Compression/Expansion, and Impulse."""
        try:
            if not context.candles:
                raise ClassificationException("No candles provided for structure classification")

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

            if len(df) < 15:
                return ClassifierResult(
                    predicted_regime=None,
                    confidence=50.0,
                    signals={"market_structure": MarketStructure.CORRECTION, "reason": "Insufficient candles"}
                )

            # 1. Identify swing points (local peaks/valleys with window size of 3)
            highs = df["high"]
            lows = df["low"]
            closes = df["close"]

            swing_highs = []
            swing_lows = []

            for i in range(3, len(df) - 3):
                # Local peak check
                if (highs[i] > highs[i-1] and highs[i] > highs[i-2] and highs[i] > highs[i-3] and
                        highs[i] > highs[i+1] and highs[i] > highs[i+2] and highs[i] > highs[i+3]):
                    swing_highs.append((i, highs[i]))
                # Local trough check
                if (lows[i] < lows[i-1] and lows[i] < lows[i-2] and lows[i] < lows[i-3] and
                        lows[i] < lows[i+1] and lows[i] < lows[i+2] and lows[i] < lows[i+3]):
                    swing_lows.append((i, lows[i]))

            # 2. Defaults if we don't have enough swing points
            high_low_pattern = "NEUTRAL"
            bos_detected = False
            choch_detected = False
            compression_state = False
            market_structure = MarketStructure.CORRECTION
            predicted_regime: Optional[MarketRegime] = None
            confidence = 50.0

            # Narrowing range check for compression (excluding current candle)
            recent_ranges = (highs[-6:-1] - lows[-6:-1]).mean()
            older_ranges = (highs[-16:-6] - lows[-16:-6]).mean()
            if recent_ranges < older_ranges * 0.7:
                compression_state = True
                market_structure = MarketStructure.COMPRESSION

            # Compare swing points for HH/HL or LH/LL
            if len(swing_highs) >= 2 and len(swing_lows) >= 2:
                sh1_idx, sh1_val = swing_highs[-2]
                sh2_idx, sh2_val = swing_highs[-1]
                sl1_idx, sl1_val = swing_lows[-2]
                sl2_idx, sl2_val = swing_lows[-1]

                if sh2_val > sh1_val and sl2_val > sl1_val:
                    high_low_pattern = "HH_HL"
                    market_structure = MarketStructure.HIGHER_HIGH
                    if closes.iloc[-1] > sh2_val:
                        bos_detected = True
                        market_structure = MarketStructure.BREAK_OF_STRUCTURE
                        predicted_regime = MarketRegime.BREAKOUT
                        confidence = 75.0
                elif sh2_val < sh1_val and sl2_val < sl1_val:
                    high_low_pattern = "LH_LL"
                    market_structure = MarketStructure.LOWER_LOW
                    if closes.iloc[-1] < sl2_val:
                        bos_detected = True
                        market_structure = MarketStructure.BREAK_OF_STRUCTURE
                        predicted_regime = MarketRegime.BREAKDOWN
                        confidence = 75.0
                else:
                    # Mixed structure, look for CHOCH
                    # Bullish CHOCH: Price breaks above the previous LH in a downtrend
                    if sh2_val < sh1_val and closes.iloc[-1] > sh2_val:
                        choch_detected = True
                        market_structure = MarketStructure.CHANGE_OF_CHARACTER
                        predicted_regime = MarketRegime.REVERSAL
                        confidence = 80.0
                    # Bearish CHOCH: Price breaks below the previous HL in an uptrend
                    elif sl2_val > sl1_val and closes.iloc[-1] < sl2_val:
                        choch_detected = True
                        market_structure = MarketStructure.CHANGE_OF_CHARACTER
                        predicted_regime = MarketRegime.REVERSAL
                        confidence = 80.0

            # If compression detected, check if we're breaking out of compression
            if compression_state and predicted_regime is None:
                # Find maximum and minimum of the compression range (excluding current candle)
                comp_high = highs[-6:-1].max()
                comp_low = lows[-6:-1].min()
                if closes.iloc[-1] > comp_high:
                    predicted_regime = MarketRegime.BREAKOUT
                    confidence = 85.0
                    market_structure = MarketStructure.EXPANSION
                elif closes.iloc[-1] < comp_low:
                    predicted_regime = MarketRegime.BREAKDOWN
                    confidence = 85.0
                    market_structure = MarketStructure.EXPANSION


            signals = {
                "high_low_pattern": high_low_pattern,
                "bos_detected": bos_detected,
                "choch_detected": choch_detected,
                "compression_state": compression_state,
                "market_structure": market_structure,
            }

            return ClassifierResult(
                predicted_regime=predicted_regime,
                confidence=confidence,
                signals=signals,
            )

        except Exception as exc:
            raise ClassificationException(f"StructureClassifier failed: {exc}") from exc
