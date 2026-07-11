"""Domain entities for the Approval Workflow Engine."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class ApprovalStatus:
    """Approval session lifecycle states."""

    CREATED = "CREATED"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    ARCHIVED = "ARCHIVED"


VALID_TRANSITIONS: dict[str, list[str]] = {
    ApprovalStatus.CREATED: [ApprovalStatus.PENDING, ApprovalStatus.REJECTED],
    ApprovalStatus.PENDING: [
        ApprovalStatus.APPROVED,
        ApprovalStatus.REJECTED,
        ApprovalStatus.EXPIRED,
    ],
    ApprovalStatus.APPROVED: [ApprovalStatus.ARCHIVED],
    ApprovalStatus.REJECTED: [ApprovalStatus.ARCHIVED],
    ApprovalStatus.EXPIRED: [ApprovalStatus.ARCHIVED],
    ApprovalStatus.ARCHIVED: [],
}


# ---------------------------------------------------------------------------
# Trade Card  (frontend-friendly, no internal AI chain-of-thought exposed)
# ---------------------------------------------------------------------------


class TradeCard(BaseModel):
    """Immutable, frontend-safe trade summary card."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    instrument: str
    option_type: str  # CE / PE
    strike: float
    expiry: str  # e.g. "2025-01-30"
    recommendation: str  # BUY / SELL
    entry_zone_low: float
    entry_zone_high: float
    suggested_stoploss: float
    suggested_target: float
    expected_rr: float
    probability: float
    confidence: float
    market_regime: str
    strategy: str
    trade_quality: str  # EXCELLENT / GOOD / AVERAGE / POOR
    reason_summary: str
    evidence_summary: str
    risk_score: float
    capital_required: float
    quantity: int
    approval_timeout_seconds: int


class RiskSummary(BaseModel):
    """Frontend-safe risk summary."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    risk_score: float
    max_loss: float
    capital_required: float
    risk_per_trade_pct: float
    daily_loss_remaining: float
    checks_passed: list[str]
    checks_failed: list[str]


class EvidenceSummary(BaseModel):
    """Frontend-safe evidence points."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    bullish_signals: list[str]
    bearish_signals: list[str]
    neutral_signals: list[str]
    debate_outcome: str
    research_quality: str


# ---------------------------------------------------------------------------
# Approval Session  (immutable aggregate)
# ---------------------------------------------------------------------------


class ApprovalSession(BaseModel):
    """An immutable approval session aggregate.

    Created once per RiskApproved event; its state progresses through the
    CREATED → PENDING → APPROVED/REJECTED/EXPIRED → ARCHIVED lifecycle.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    approval_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    status: str = ApprovalStatus.CREATED
    expires_in: int  # seconds until expiry from created_at
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None
    approved_at: datetime | None = None
    rejected_at: datetime | None = None
    expired_at: datetime | None = None
    archived_at: datetime | None = None
    approved_by: UUID | None = None
    rejected_by: UUID | None = None
    rejection_reason: str | None = None

    # Trade details
    trade_card: TradeCard | None = None
    risk_summary: RiskSummary | None = None
    evidence_summary: EvidenceSummary | None = None

    # Audit trail
    trader_ip: str | None = None
    decision_id: UUID | None = None
    risk_id: UUID | None = None

    def transition_to(self, new_status: str) -> "ApprovalSession":
        """Return a new session with an updated status, enforcing transition rules."""
        allowed = VALID_TRANSITIONS.get(self.status, [])
        if new_status not in allowed:
            raise ValueError(
                f"Invalid transition from {self.status!r} to {new_status!r}. "
                f"Allowed: {allowed}"
            )
        now = datetime.now(UTC)
        updates: dict[str, Any] = {"status": new_status, "updated_at": now}

        if new_status == ApprovalStatus.APPROVED:
            updates["approved_at"] = now
        elif new_status == ApprovalStatus.REJECTED:
            updates["rejected_at"] = now
        elif new_status == ApprovalStatus.EXPIRED:
            updates["expired_at"] = now
        elif new_status == ApprovalStatus.ARCHIVED:
            updates["archived_at"] = now

        return self.model_copy(update=updates)

    @property
    def is_terminal(self) -> bool:
        """Return True if the session cannot transition further."""
        return self.status == ApprovalStatus.ARCHIVED

    @property
    def seconds_remaining(self) -> float:
        """Return seconds until expiry (0 if already expired)."""
        if self.expires_at is None:
            return float(self.expires_in)
        delta = (self.expires_at - datetime.now(UTC)).total_seconds()
        return max(0.0, delta)

    @property
    def is_expired(self) -> bool:
        """Return True if the session has passed its expiry time."""
        if self.expires_at is None:
            return False
        return datetime.now(UTC) > self.expires_at


# ---------------------------------------------------------------------------
# Audit Record  (immutable, append-only)
# ---------------------------------------------------------------------------


class ApprovalAuditRecord(BaseModel):
    """An immutable audit log entry for an approval action."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    audit_id: UUID = Field(default_factory=uuid4)
    approval_id: UUID
    correlation_id: UUID
    action: str  # CREATED / APPROVED / REJECTED / EXPIRED / ARCHIVED / LOCK_ACQUIRED / LOCK_RELEASED
    actor_id: UUID | None = None
    trader_ip: str | None = None
    reason: str | None = None
    decision_id: UUID | None = None
    risk_id: UUID | None = None
    duration_ms: float | None = None
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Workflow Lock  (distributed exactly-once semantics)
# ---------------------------------------------------------------------------


class WorkflowLock(BaseModel):
    """A distributed workflow lock preventing duplicate approvals."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    lock_id: UUID = Field(default_factory=uuid4)
    approval_id: UUID
    correlation_id: UUID
    acquired_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime
    holder: str = "approval_coordinator"


# ---------------------------------------------------------------------------
# Countdown payload (WebSocket)
# ---------------------------------------------------------------------------


class ApprovalCountdown(BaseModel):
    """Countdown payload broadcast via WebSocket."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    approval_id: UUID
    correlation_id: UUID
    seconds_remaining: float
    status: str
