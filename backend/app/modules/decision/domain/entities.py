"""Decision domain entities."""

from datetime import UTC, datetime
from typing import Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class TradeRecommendation(BaseModel):
    """The structured recommendation outcome compiled by the Decision Department."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    recommendation_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    action: Literal["BUY", "SELL", "WAIT", "REJECT"]
    symbol: str
    option_type: Literal["CE", "PE"]
    strike_price: float
    entry_price: Optional[float] = None
    stop_loss: float
    target_1: float
    target_2: Optional[float] = None
    quantity: int = 1
    probability_score: float
    confidence_score: float
    risk_reward_ratio: float
    reasoning: str
    key_factors: list[str]
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
