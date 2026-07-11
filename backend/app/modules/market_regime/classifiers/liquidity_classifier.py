"""Liquidity Classifier for Market Regime Engine."""

from backend.app.modules.market_regime.domain.enums import LiquidityGrade
from backend.app.modules.market_regime.domain.entities import RegimeContext, ClassifierResult
from backend.app.modules.market_regime.domain.exceptions import ClassificationException


class LiquidityClassifier:
    """Classifies the market liquidity condition based on spread, depth, and slippage."""

    def classify(self, context: RegimeContext) -> ClassifierResult:
        """Classify liquidity conditions into Excellent, Good, Average, or Poor."""
        try:
            # Try to fetch liquidity metrics from the context
            liq = context.indicator_set.liquidity
            
            # Default fallback values
            spread = liq.bid_ask_spread if liq.bid_ask_spread is not None else 0.05
            depth = liq.depth_ratio if liq.depth_ratio is not None else 1.0
            score = liq.liquidity_score if liq.liquidity_score is not None else 75.0
            slippage = liq.slippage_estimate if liq.slippage_estimate is not None else 0.02
            execution = liq.execution_quality_score if liq.execution_quality_score is not None else 80.0

            # Override with composite MarketQuality liquidity score if available
            if context.market_quality and context.market_quality.liquidity_score is not None:
                score = context.market_quality.liquidity_score

            # Classify based on score
            if score >= 85.0:
                grade = LiquidityGrade.EXCELLENT
                confidence = float(score)
            elif score >= 70.0:
                grade = LiquidityGrade.GOOD
                confidence = float(score)
            elif score >= 50.0:
                grade = LiquidityGrade.AVERAGE
                confidence = float(100.0 - abs(score - 60.0) * 2)
            else:
                grade = LiquidityGrade.POOR
                confidence = float(100.0 - score)

            signals = {
                "bid_ask_spread": spread,
                "depth_ratio": depth,
                "execution_score": execution,
                "slippage": slippage,
                "volume_participation": score,
                "grade": grade,
            }

            # Liquidity doesn't vote for a primary regime directly, but supports the consensus
            return ClassifierResult(
                predicted_regime=None,
                confidence=confidence,
                signals=signals,
            )

        except Exception as exc:
            raise ClassificationException(f"LiquidityClassifier failed: {exc}") from exc
