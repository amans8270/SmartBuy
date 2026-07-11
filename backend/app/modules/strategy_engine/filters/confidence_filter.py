"""Confidence Filter for Strategy eligibility."""

from typing import Tuple
from backend.app.modules.strategy_engine.domain.entities import Strategy


class ConfidenceFilter:
    """Verifies that market quality, consensus confidence, and trend strength exceed the strategy's minimum thresholds."""

    def is_eligible(
        self,
        strategy: Strategy,
        market_quality_score: float,
        regime_confidence: float,
        liquidity_score: float,
        trend_strength_score: float,
    ) -> Tuple[bool, str]:
        """Check if market confidence metrics exceed strategy thresholds."""
        if market_quality_score < strategy.min_market_quality:
            return False, f"Market Quality ({market_quality_score:.1f}) below minimum threshold ({strategy.min_market_quality})"
            
        if regime_confidence < strategy.min_confidence:
            return False, f"Regime Confidence ({regime_confidence:.1f}) below minimum threshold ({strategy.min_confidence})"

        if liquidity_score < strategy.min_liquidity:
            return False, f"Liquidity ({liquidity_score:.1f}) below minimum threshold ({strategy.min_liquidity})"

        if trend_strength_score < strategy.min_trend_strength:
            return False, f"Trend Strength ({trend_strength_score:.1f}) below minimum threshold ({strategy.min_trend_strength})"

        return True, "Confidence thresholds satisfied"
