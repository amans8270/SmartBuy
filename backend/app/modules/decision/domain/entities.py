"""Decision Department domain entities."""

from datetime import UTC, datetime
from uuid import UUID, uuid4
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.decision.domain.enums import DecisionRecommendation, TradeQuality


class DecisionReport(BaseModel):
    """Immutable final decision report output (SB-DEC-001)."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    decision_id: UUID = Field(default_factory=uuid4)
    recommendation: DecisionRecommendation
    confidence: float = Field(ge=0.0, le=100.0)
    quality: TradeQuality
    probability: float = Field(ge=0.0, le=1.0)
    expected_rr: float = Field(ge=0.0)
    reasoning: List[str] = Field(default_factory=list)
    timestamp: datetime

    # Recommendation Details
    direction: str
    expected_holding_time: str
    expiry: str
    strike: str
    entry_zone: str
    stop_loss_suggestion: float
    target_suggestion: float


# ── Legacy TradeRecommendation Class for Compatibility ──────────────────────

class TradeRecommendation(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    recommendation_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    action: str
    symbol: str
    option_type: str
    strike_price: float
    entry_price: float
    stop_loss: float
    target_1: float
    target_2: float = 0.0
    quantity: int
    probability_score: float
    confidence_score: float
    risk_reward_ratio: float
    reasoning: str
    key_factors: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

