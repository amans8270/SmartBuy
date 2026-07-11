"""Decision Report Builder."""

from datetime import datetime, UTC
from uuid import uuid4
from typing import List, Dict, Any

from backend.app.modules.decision.domain.entities import DecisionReport
from backend.app.modules.decision.domain.enums import DecisionRecommendation, TradeQuality


class DecisionReportBuilder:
    """Builds finalized, immutable DecisionReport entities."""

    def build_report(
        self,
        recommendation: DecisionRecommendation,
        confidence: float,
        quality: TradeQuality,
        probability: float,
        expected_rr: float,
        reasoning: List[str],
        rec_details: Dict[str, Any],
    ) -> DecisionReport:
        """Coalesce constituents into a frozen DecisionReport."""
        return DecisionReport(
            decision_id=uuid4(),
            recommendation=recommendation,
            confidence=confidence,
            quality=quality,
            probability=probability,
            expected_rr=expected_rr,
            reasoning=reasoning,
            timestamp=datetime.now(UTC),
            direction=rec_details.get("direction", "LONG"),
            expected_holding_time=rec_details.get("expected_holding_time", "30m"),
            expiry=rec_details.get("expiry", "CURRENT_WEEK"),
            strike=rec_details.get("strike", "24000 CE"),
            entry_zone=rec_details.get("entry_zone", "0.0"),
            stop_loss_suggestion=rec_details.get("stop_loss_suggestion", 0.0),
            target_suggestion=rec_details.get("target_suggestion", 0.0),
        )
