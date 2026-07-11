"""Trade Quality Engine."""

import structlog

from backend.app.modules.decision.domain.enums import TradeQuality

logger = structlog.get_logger(__name__)


class TradeQualityEngine:
    """Evaluates consolidated evidence metrics and debate checks to assign opportunity quality letter grades."""

    def determine_quality(self, evidence_score: float, debate_outcome: str) -> TradeQuality:
        """Assign letter grade (A+ to D or REJECT) representing setup risk characteristics."""
        if debate_outcome == "FAILED":
            quality = TradeQuality.REJECT
        elif evidence_score >= 95.0 and debate_outcome == "PASSED":
            quality = TradeQuality.A_PLUS
        elif evidence_score >= 85.0 and debate_outcome == "PASSED":
            quality = TradeQuality.A
        elif evidence_score >= 75.0:
            quality = TradeQuality.B
        elif evidence_score >= 60.0:
            quality = TradeQuality.C
        elif evidence_score >= 50.0:
            quality = TradeQuality.D
        else:
            quality = TradeQuality.REJECT

        logger.info("trade_quality_determined", score=evidence_score, quality=quality.value)
        return quality
