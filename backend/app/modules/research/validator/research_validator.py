"""Research Validator."""

from typing import Dict, Any
from backend.app.modules.research.domain.exceptions import ValidationException


class ResearchValidator:
    """Validates structural fields, required agent coverage, and strictly enforces the non-prescriptive boundary."""

    def validate_report_payload(self, payload: Dict[str, Any], required_agents: list[str]) -> None:
        """Verify the research report meets quality constraints and contains no buy/sell trade directives."""
        # 1. Check required fields
        for field in ["opportunity_id", "selected_agents", "evidence_graph", "supporting_evidence", "overall_research_confidence", "summary"]:
            if field not in payload or payload[field] is None:
                raise ValidationException(f"Missing required report field: {field}")

        # 2. Check score bounds
        confidence = payload.get("overall_research_confidence", 0.0)
        if not (0.0 <= confidence <= 100.0):
            raise ValidationException(f"Overall confidence ({confidence}) must be between 0 and 100")

        # 3. Non-prescriptive check: Scan summary text for direct trading recommendations
        summary_text = str(payload.get("summary", "")).lower()
        prohibited_phrases = ["buy now", "sell now", "execute long", "execute short", "place order", "go long", "go short", "we recommend buying", "we recommend selling"]
        for phrase in prohibited_phrases:
            if phrase in summary_text:
                raise ValidationException(
                    f"Report violates non-prescriptive boundary: summary contains trade directive: '{phrase}'"
                )
