"""Domain entities for the Trade Review Workspace & Approval Center."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class ReviewStatus:
    """Approval Center review session lifecycle states."""

    CREATED = "CREATED"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PAPER = "PAPER"
    WATCH = "WATCH"
    EXPIRED = "EXPIRED"
    ARCHIVED = "ARCHIVED"


VALID_TRANSITIONS: dict[str, list[str]] = {
    ReviewStatus.CREATED: [ReviewStatus.PENDING, ReviewStatus.REJECTED],
    ReviewStatus.PENDING: [
        ReviewStatus.APPROVED,
        ReviewStatus.REJECTED,
        ReviewStatus.PAPER,
        ReviewStatus.WATCH,
        ReviewStatus.EXPIRED,
    ],
    ReviewStatus.APPROVED: [ReviewStatus.ARCHIVED],
    ReviewStatus.REJECTED: [ReviewStatus.ARCHIVED],
    ReviewStatus.PAPER: [ReviewStatus.ARCHIVED],
    ReviewStatus.WATCH: [ReviewStatus.ARCHIVED],
    ReviewStatus.EXPIRED: [ReviewStatus.ARCHIVED],
    ReviewStatus.ARCHIVED: [],
}


# ---------------------------------------------------------------------------
# Workspace Schema Structure
# ---------------------------------------------------------------------------


class TradeRecommendationSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    recommendation: str  # BUY / SELL
    instrument: str
    strike: str
    expiry: str
    confidence: float  # e.g., 96.0
    probability: float  # e.g., 84.0
    trade_quality: str  # e.g., "A+"
    expected_rr: float
    expected_holding: str


class MarketOverviewSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    market_regime: str
    liquidity: str
    volatility: str
    trend_strength: float
    momentum: float
    market_quality: float


class AIResearchSummarySection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    trend_ai: str
    momentum_ai: str
    price_action: str
    volume: str
    options: str
    liquidity: str
    volatility: str
    smart_money: str


class EvidenceItem(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    confidence: float
    weight: float
    supporting_observations: list[str]


class EvidenceGraphSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    trend: EvidenceItem
    options: EvidenceItem
    volume: EvidenceItem
    liquidity: EvidenceItem
    price_action: EvidenceItem
    momentum: EvidenceItem


class CaseSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    title: str
    points: list[str]


class RiskCaseSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    max_risk: float
    daily_remaining_loss: float
    position_size: int
    capital_required: float
    liquidity_risk: str
    volatility_risk: str


class HistoricalSimilarTradesSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    similar_trades: int
    win_rate: float  # e.g., 82.0
    average_rr: float
    average_holding: str
    largest_drawdown: float  # e.g., 9.0
    best_profit: str


class TraderNotesSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    todays_bias: str
    important_level: float
    avoid: str
    special_notes: str


class TimelineEvent(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    time: str
    event: str


class TradeTimelineSection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    events: list[TimelineEvent]


class ReviewWorkspace(BaseModel):
    """The fully structured 10-section workspace layout."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    section_1_recommendation: TradeRecommendationSection
    section_2_market: MarketOverviewSection
    section_3_research: AIResearchSummarySection
    section_4_evidence: EvidenceGraphSection
    section_5_bull_case: CaseSection
    section_6_bear_case: CaseSection
    section_7_risk: RiskCaseSection
    section_8_history: HistoricalSimilarTradesSection
    section_9_notes: TraderNotesSection
    section_10_timeline: TradeTimelineSection


# ---------------------------------------------------------------------------
# Session & Audit Entities
# ---------------------------------------------------------------------------


class ReviewSession(BaseModel):
    """An immutable review session aggregate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    review_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    status: str = ReviewStatus.CREATED
    expires_in: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None
    actioned_at: datetime | None = None
    archived_at: datetime | None = None
    actioned_by: UUID | None = None
    rejection_reason: str | None = None

    # Workspace structure
    workspace: ReviewWorkspace | None = None

    # Reference ids
    decision_id: UUID | None = None
    risk_id: UUID | None = None
    trader_ip: str | None = None

    def transition_to(self, new_status: str) -> "ReviewSession":
        """Return a new session with an updated status, enforcing rules."""
        allowed = VALID_TRANSITIONS.get(self.status, [])
        if new_status not in allowed:
            raise ValueError(
                f"Invalid transition from {self.status!r} to {new_status!r}. "
                f"Allowed: {allowed}"
            )
        now = datetime.now(UTC)
        updates: dict[str, Any] = {"status": new_status, "updated_at": now}

        if new_status in (
            ReviewStatus.APPROVED,
            ReviewStatus.REJECTED,
            ReviewStatus.PAPER,
            ReviewStatus.WATCH,
            ReviewStatus.EXPIRED,
        ):
            updates["actioned_at"] = now
        elif new_status == ReviewStatus.ARCHIVED:
            updates["archived_at"] = now

        return self.model_copy(update=updates)

    @property
    def seconds_remaining(self) -> float:
        """Return seconds until expiry."""
        if self.expires_at is None:
            return float(self.expires_in)
        delta = (self.expires_at - datetime.now(UTC)).total_seconds()
        return max(0.0, delta)

    @property
    def is_expired(self) -> bool:
        """Return True if session has expired."""
        if self.expires_at is None:
            return False
        return datetime.now(UTC) > self.expires_at


class ReviewActionRecord(BaseModel):
    """Record of a trader manual action taken on a review session."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    action_id: UUID = Field(default_factory=uuid4)
    review_id: UUID
    correlation_id: UUID
    action: str  # APPROVE / REJECT / WATCH / PAPER / EDIT_RISK / DISMISS
    actor_id: UUID
    trader_ip: str | None = None
    notes: str | None = None
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ReviewAuditRecord(BaseModel):
    """An immutable audit trail entry."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    audit_id: UUID = Field(default_factory=uuid4)
    review_id: UUID
    correlation_id: UUID
    action: str
    actor_id: UUID | None = None
    trader_ip: str | None = None
    details: str | None = None
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReviewWorkflowLock(BaseModel):
    """Distributed lock avoiding concurrent trade decisions."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    lock_id: UUID = Field(default_factory=uuid4)
    review_id: UUID
    correlation_id: UUID
    acquired_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime
    holder: str = "review_coordinator"
