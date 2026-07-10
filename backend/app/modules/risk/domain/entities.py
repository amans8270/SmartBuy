"""Risk domain entities."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class RiskCheck(BaseModel):
    """A single risk validation check result."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    name: str
    passed: bool
    calculated_value: float
    threshold: float
    message: str


class RiskAssessment(BaseModel):
    """The complete risk assessment for a trade."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    assessment_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    decision: Literal["APPROVED", "REJECTED"]
    calculated_quantity: int
    position_value: float
    max_loss_amount: float
    daily_loss_used_today: float
    daily_loss_remaining: float
    checks: list[RiskCheck]
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
