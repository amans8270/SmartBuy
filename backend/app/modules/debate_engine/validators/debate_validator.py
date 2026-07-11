"""Debate Validator."""

from typing import Dict, Any
from backend.app.modules.debate_engine.domain.exceptions import ValidationException


class DebateValidator:
    """Verifies debate session outputs and agent payload compliance before persisting reports."""

    def validate_debate_inputs(self, payload: Dict[str, Any]) -> None:
        """Verify presence of all inputs (Research Report, Opportunity, Strategy)."""
        required_keys = ["research_report", "opportunity", "strategy", "market_regime", "market_snapshot"]
        for key in required_keys:
            if key not in payload or payload[key] is None:
                raise ValidationException(f"Missing required debate input key: {key}")

    def validate_debate_cases(self, bull: Any, bear: Any, risk: Any) -> None:
        """Assert completeness and boundary ranges of all agent outputs."""
        if not bull or not hasattr(bull, "confidence") or not (0.0 <= bull.confidence <= 100.0):
            raise ValidationException(f"Invalid Bull Case confidence: {getattr(bull, 'confidence', None)}")

        if not bear or not hasattr(bear, "confidence") or not (0.0 <= bear.confidence <= 100.0):
            raise ValidationException(f"Invalid Bear Case confidence: {getattr(bear, 'confidence', None)}")

        if not risk or not hasattr(risk, "confidence") or not (0.0 <= risk.confidence <= 100.0):
            raise ValidationException(f"Invalid Risk Case confidence: {getattr(risk, 'confidence', None)}")
