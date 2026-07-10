"""Validation engines and schemas for Decision module."""

from typing import Literal
from pydantic import BaseModel, Field, ValidationError


class LLMPrediction(BaseModel):
    """Structured trading decision output from RecommendationEngine."""

    action: Literal["BUY", "SELL", "WAIT", "REJECT"]
    option_type: Literal["CE", "PE", "NONE"]
    strike_logic: Literal["ATM", "ITM", "OTM", "NONE"]
    stop_loss_logic: str
    target_logic: str


def validate_prediction(json_str: str) -> LLMPrediction:
    """Validate JSON string strictly matching LLMPrediction schema with a fallback."""
    try:
        # Use Pydantic's model_validate_json with strict validation
        return LLMPrediction.model_validate_json(json_str, strict=True)
    except ValidationError:
        # Return fallback on validation failure
        return LLMPrediction(
            action="WAIT",
            option_type="NONE",
            strike_logic="NONE",
            stop_loss_logic="Fallback applied due to validation failure.",
            target_logic="None",
        )
