"""Risk management events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class RiskApprovedPayload(BaseModel):
    """Payload for RiskApproved."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    direction: str
    risk_score: float
    risk_amount: float
    max_loss: float


class RiskRejectedPayload(BaseModel):
    """Payload for RiskRejected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    direction: str
    rejection_reason: str
    risk_score: float


class QuantityCalculatedPayload(BaseModel):
    """Payload for QuantityCalculated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    quantity: int
    lot_size: int
    capital_allocated: float
    risk_per_trade_pct: float


class DailyLossLimitReachedPayload(BaseModel):
    """Payload for DailyLossLimitReached."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    daily_pnl: float
    daily_loss_limit: float
    remaining_trades_allowed: int = 0


class RiskValidationCompletedPayload(BaseModel):
    """Payload for RiskValidationCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    passed: bool
    risk_score: float
    checks: list[str]


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "risk"


class RiskApproved(DomainEvent):
    """Emitted when a trade passes risk validation."""

    symbol: str
    direction: str
    risk_score: float
    risk_amount: float
    max_loss: float

    event_name: str = Field(default="RiskApproved")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RiskApprovedPayload(
            **{k: values[k] for k in RiskApprovedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RiskRejected(DomainEvent):
    """Emitted when a trade fails risk validation."""

    symbol: str
    direction: str
    rejection_reason: str
    risk_score: float

    event_name: str = Field(default="RiskRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RiskRejectedPayload(
            **{k: values[k] for k in RiskRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class QuantityCalculated(DomainEvent):
    """Emitted when position size is calculated."""

    symbol: str
    quantity: int
    lot_size: int
    capital_allocated: float
    risk_per_trade_pct: float

    event_name: str = Field(default="QuantityCalculated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = QuantityCalculatedPayload(
            **{k: values[k] for k in QuantityCalculatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class DailyLossLimitReached(DomainEvent):
    """Emitted when the daily loss limit is hit."""

    daily_pnl: float
    daily_loss_limit: float
    remaining_trades_allowed: int = 0

    event_name: str = Field(default="DailyLossLimitReached")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = DailyLossLimitReachedPayload(
            **{k: values[k] for k in DailyLossLimitReachedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RiskValidationCompleted(DomainEvent):
    """Emitted when risk validation finishes (pass or fail)."""

    symbol: str
    passed: bool
    risk_score: float
    checks: list[str]

    event_name: str = Field(default="RiskValidationCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RiskValidationCompletedPayload(
            **{k: values[k] for k in RiskValidationCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values
