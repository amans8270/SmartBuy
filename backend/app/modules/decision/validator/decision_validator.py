"""Decision Validator."""

from typing import Dict, Any
from backend.app.modules.decision.domain.exceptions import ValidationException


class DecisionValidator:
    """Validates that all preceding gates (Research, Debate, Opportunity) are fully met before making decisions."""

    def validate_preconditions(self, inputs: Dict[str, Any]) -> None:
        """Confirm all necessary preceding reports and strategy details exist."""
        # 1. Research completed
        research_report = inputs.get("research_report")
        if not research_report:
            raise ValidationException("Precondition failed: Research report is missing or not completed")

        # 2. Debate completed
        debate_report = inputs.get("debate_report")
        if not debate_report:
            raise ValidationException("Precondition failed: Debate report is missing or not completed")

        # 3. Opportunity and Strategy checks
        opportunity = inputs.get("opportunity")
        if not opportunity:
            raise ValidationException("Precondition failed: Opportunity context is missing")

        strategy = inputs.get("strategy")
        if not strategy or not strategy.strip():
            raise ValidationException("Precondition failed: Strategy is not active or empty")

    def validate_recommendation(self, recommendation: str, confidence: float) -> None:
        """Validate confidence score ranges."""
        if not (0.0 <= confidence <= 100.0):
            raise ValidationException(f"Calibrated confidence score {confidence} is out of bounds (0-100)")
