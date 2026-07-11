"""Quality Scorer."""

from typing import Dict
from backend.app.modules.trade_opportunity.domain.entities import ScoringMetrics


class QualityScorer:
    """Calculates a composite Opportunity Score (0-100) using a weighted matrix of market factor confirmations."""

    def compute(
        self,
        strategy_alignment: float,  # 0-100
        market_quality_score: float,  # 0-100
        trend_strength_score: float,  # 0-100
        liquidity_score: float,  # 0-100
        option_flow_score: float,  # 0-100
        volatility_score: float,  # 0-100
        volume_score: float,  # 0-100
        structure_score: float,  # 0-100
    ) -> float:
        """Compute the overall opportunity quality score out of 100."""
        score = (
            strategy_alignment * 0.15 +
            market_quality_score * 0.15 +
            trend_strength_score * 0.15 +
            liquidity_score * 0.15 +
            option_flow_score * 0.10 +
            volatility_score * 0.10 +
            volume_score * 0.10 +
            structure_score * 0.10
        )
        return float(min(100.0, max(0.0, score)))
