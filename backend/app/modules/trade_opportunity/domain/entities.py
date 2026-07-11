"""Trade Opportunity Engine domain entities."""

from datetime import datetime
from uuid import UUID, uuid4
from typing import Dict, Any, List
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.trade_opportunity.domain.enums import OpportunityStatus


class TradeOpportunity(BaseModel):
    """Immutable trade opportunity candidate containing parameters, scoring metrics, and description metadata."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    opportunity_id: UUID = Field(default_factory=uuid4)
    instrument: str
    option: str  # e.g., "58200 CE"
    strategy: str
    score: float = Field(ge=0.0, le=100.0)
    priority: int  # 1, 2, 3, or 4 (discarded)
    status: OpportunityStatus = OpportunityStatus.NEW
    market_regime: str
    reason: str
    created_at: datetime


class ScoringMetrics(BaseModel):
    """Constituent score components calculated by the Quality Scorer."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    strategy_alignment: float
    market_quality: float
    trend_strength: float
    liquidity: float
    option_flow: float
    volatility: float
    volume_confirmation: float
    structural_confirmation: float
