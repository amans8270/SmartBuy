"""Pydantic DTO models and Request schemas for the Trade Review Workspace API."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# API Request Models
# ---------------------------------------------------------------------------


class ApproveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: UUID
    trader_ip: str | None = Field(default=None, description="IP address of the trader")


class RejectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: UUID
    reason: str = Field(min_length=1, max_length=500, description="Reason for rejection")
    trader_ip: str | None = None


class WatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: UUID
    trader_ip: str | None = None


class PaperRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: UUID
    trader_ip: str | None = None


# ---------------------------------------------------------------------------
# Workspace layout DTOs (Pydantic equivalents for frontend serialization)
# ---------------------------------------------------------------------------


class TradeRecommendationDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    recommendation: str
    instrument: str
    strike: str
    expiry: str
    confidence: float
    probability: float
    trade_quality: str
    expected_rr: float
    expected_holding: str


class MarketOverviewDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    market_regime: str
    liquidity: str
    volatility: str
    trend_strength: float
    momentum: float
    market_quality: float


class AIResearchSummaryDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    trend_ai: str
    momentum_ai: str
    price_action: str
    volume: str
    options: str
    liquidity: str
    volatility: str
    smart_money: str


class EvidenceItemDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    confidence: float
    weight: float
    supporting_observations: list[str]


class EvidenceGraphDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    trend: EvidenceItemDTO
    options: EvidenceItemDTO
    volume: EvidenceItemDTO
    liquidity: EvidenceItemDTO
    price_action: EvidenceItemDTO
    momentum: EvidenceItemDTO


class CaseDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    title: str
    points: list[str]


class RiskCaseDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    max_risk: float
    daily_remaining_loss: float
    position_size: int
    capital_required: float
    liquidity_risk: str
    volatility_risk: str


class HistoricalSimilarTradesDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    similar_trades: int
    win_rate: float
    average_rr: float
    average_holding: str
    largest_drawdown: float
    best_profit: str


class TraderNotesDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    todays_bias: str
    important_level: float
    avoid: str
    special_notes: str


class TimelineEventDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    time: str
    event: str


class TradeTimelineDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    events: list[TimelineEventDTO]


class ReviewWorkspaceDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    section_1_recommendation: TradeRecommendationDTO
    section_2_market: MarketOverviewDTO
    section_3_research: AIResearchSummaryDTO
    section_4_evidence: EvidenceGraphDTO
    section_5_bull_case: CaseDTO
    section_6_bear_case: CaseDTO
    section_7_risk: RiskCaseDTO
    section_8_history: HistoricalSimilarTradesDTO
    section_9_notes: TraderNotesDTO
    section_10_timeline: TradeTimelineDTO


# ---------------------------------------------------------------------------
# API Session DTOs
# ---------------------------------------------------------------------------


class ReviewSessionDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    review_id: UUID
    correlation_id: UUID
    status: str
    expires_in: int
    seconds_remaining: float
    created_at: datetime
    expires_at: datetime | None
    actioned_at: datetime | None
    workspace: ReviewWorkspaceDTO | None


class PendingReviewDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    review_id: UUID
    correlation_id: UUID
    status: str
    seconds_remaining: float
    expires_at: datetime | None
    workspace: ReviewWorkspaceDTO | None


class ReviewHistoryItemDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    review_id: UUID
    correlation_id: UUID
    status: str
    created_at: datetime
    actioned_at: datetime | None
    rejection_reason: str | None
    recommendation: str | None
    instrument: str | None
    trade_quality: str | None


# ---------------------------------------------------------------------------
# WebSocket Broadcast payloads
# ---------------------------------------------------------------------------


class CountdownDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    review_id: UUID
    correlation_id: UUID
    seconds_remaining: float
    status: str
    event: str = "countdown"


class ReviewEventDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    review_id: UUID
    correlation_id: UUID
    status: str
    event: str  # workspace_created / workspace_updated / action_processed / countdown / review_closed
    workspace: ReviewWorkspaceDTO | None = None
    message: str | None = None
