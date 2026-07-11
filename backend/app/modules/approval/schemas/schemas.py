"""Pydantic schemas for the Approval API — DTOs for frontend consumption.

These schemas are the *only* surface exposed to the frontend.
Internal AI prompts, chain-of-thought, and model details are never
included here.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------


class ApproveRequest(BaseModel):
    """Request body for POST /approval/approve."""

    model_config = ConfigDict(extra="forbid")

    approval_id: UUID
    trader_ip: str | None = Field(default=None, description="Optional IP address of the trader")


class RejectRequest(BaseModel):
    """Request body for POST /approval/reject."""

    model_config = ConfigDict(extra="forbid")

    approval_id: UUID
    reason: str = Field(min_length=1, max_length=500, description="Reason for rejection")
    trader_ip: str | None = None


# ---------------------------------------------------------------------------
# Trade card DTO
# ---------------------------------------------------------------------------


class TradeCardDTO(BaseModel):
    """Frontend-safe trade card — no internal AI prompts exposed."""

    model_config = ConfigDict(frozen=True)

    instrument: str
    option_type: str
    strike: float
    expiry: str
    recommendation: str
    entry_zone_low: float
    entry_zone_high: float
    suggested_stoploss: float
    suggested_target: float
    expected_rr: float
    probability: float
    confidence: float
    market_regime: str
    strategy: str
    trade_quality: str
    reason_summary: str
    evidence_summary: str
    risk_score: float
    capital_required: float
    quantity: int
    approval_timeout_seconds: int


class RiskSummaryDTO(BaseModel):
    """Frontend-safe risk summary DTO."""

    model_config = ConfigDict(frozen=True)

    risk_score: float
    max_loss: float
    capital_required: float
    risk_per_trade_pct: float
    daily_loss_remaining: float
    checks_passed: list[str]
    checks_failed: list[str]


class EvidenceSummaryDTO(BaseModel):
    """Frontend-safe evidence summary DTO."""

    model_config = ConfigDict(frozen=True)

    bullish_signals: list[str]
    bearish_signals: list[str]
    neutral_signals: list[str]
    debate_outcome: str
    research_quality: str


# ---------------------------------------------------------------------------
# Approval session DTOs
# ---------------------------------------------------------------------------


class ApprovalSessionDTO(BaseModel):
    """Full approval session response DTO."""

    model_config = ConfigDict(frozen=True)

    approval_id: UUID
    correlation_id: UUID
    status: str
    expires_in: int
    seconds_remaining: float
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None
    trade_card: TradeCardDTO | None
    risk_summary: RiskSummaryDTO | None
    evidence_summary: EvidenceSummaryDTO | None


class ApprovalStatusDTO(BaseModel):
    """Lightweight approval status response."""

    model_config = ConfigDict(frozen=True)

    approval_id: UUID
    correlation_id: UUID
    status: str
    seconds_remaining: float
    updated_at: datetime


class PendingApprovalDTO(BaseModel):
    """Pending approval response for the frontend dashboard."""

    model_config = ConfigDict(frozen=True)

    approval_id: UUID
    correlation_id: UUID
    status: str
    seconds_remaining: float
    expires_at: datetime | None
    trade_card: TradeCardDTO | None


class ApprovalHistoryItemDTO(BaseModel):
    """Single history record for the approval history list."""

    model_config = ConfigDict(frozen=True)

    approval_id: UUID
    correlation_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime
    approved_at: datetime | None
    rejected_at: datetime | None
    expired_at: datetime | None
    rejection_reason: str | None
    trade_card: TradeCardDTO | None


# ---------------------------------------------------------------------------
# Countdown DTO (WebSocket push)
# ---------------------------------------------------------------------------


class CountdownDTO(BaseModel):
    """WebSocket countdown broadcast payload."""

    model_config = ConfigDict(frozen=True)

    approval_id: UUID
    correlation_id: UUID
    seconds_remaining: float
    status: str
    event: str = "countdown"


class ApprovalEventDTO(BaseModel):
    """Generic WebSocket approval event payload."""

    model_config = ConfigDict(frozen=True)

    approval_id: UUID
    correlation_id: UUID
    status: str
    event: str  # new_approval / approved / rejected / expired
    trade_card: TradeCardDTO | None = None
    message: str | None = None
