"""Evidence Scoring Engine."""

from typing import Dict, Any
import structlog

logger = structlog.get_logger(__name__)


class EvidenceScoringEngine:
    """Combines indicators, research confidence, debate outcome strength, and strategy metrics into a single evidence score."""

    def calculate_evidence_score(
        self,
        research_confidence: float,
        debate_strength: float,
        strategy_score: float,
        market_quality: float,
        liquidity: float,
        historical_reliability: float = 0.85,
    ) -> float:
        """Calculate weighted score representing overall opportunity evidence confidence."""
        # 1. Weights
        w_research = 0.30
        w_debate = 0.20
        w_strategy = 0.20
        w_market = 0.15
        w_liquidity = 0.15

        # 2. Weighted Sum
        score = (
            (research_confidence * w_research) +
            (debate_strength * w_debate) +
            (strategy_score * w_strategy) +
            (market_quality * w_market) +
            (liquidity * w_liquidity)
        )

        # Scale slightly by historical reliability
        scaled_score = score * (0.8 + 0.2 * historical_reliability)
        evidence_score = max(0.0, min(100.0, scaled_score))

        logger.info("evidence_score_calculated", raw_score=score, evidence_score=evidence_score)
        return round(evidence_score, 2)
