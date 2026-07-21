"""Decision Department events (SB-EVT-003)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent

_SOURCE_MODULE = "decision"


# ── Payload Models ─────────────────────────────────────────────────────────


class DecisionStartedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    timestamp: str


class ConfidenceCalculatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    confidence: float
    timestamp: str


class RecommendationCreatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")
    session_id: str = ""
    opportunity_id: str = ""
    recommendation: str = ""
    confidence: float = 0.0
    quality: str = ""
    timestamp: str = ""
    # Legacy fields used by DecisionDepartment
    symbol: str | None = None
    direction: str | None = None
    entry_price: float | None = None
    stop_loss: float | None = None
    target_price: float | None = None
    reason: str | None = None


class RecommendationRejectedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    reason: str
    timestamp: str


class DecisionCompletedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")
    session_id: str = ""
    opportunity_id: str = ""
    recommendation: str = ""
    confidence: float = 0.0
    timestamp: str = ""
    # Legacy / alternate fields
    symbol: str | None = None
    decision: str | None = None
    reasons: list[str] | None = None


# ── Event Classes ──────────────────────────────────────────────────────────


class DecisionStarted(DomainEvent):
    """Emitted when decision engine evaluation starts."""

    session_id: str
    opportunity_id: str
    timestamp: str

    event_name: str = Field(default="DecisionStarted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = DecisionStartedPayload(
            **{k: values[k] for k in DecisionStartedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ConfidenceCalculated(DomainEvent):
    """Emitted when decision engine confidence score is resolved."""

    session_id: str
    opportunity_id: str
    confidence: float
    timestamp: str

    event_name: str = Field(default="ConfidenceCalculated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ConfidenceCalculatedPayload(
            **{k: values[k] for k in ConfidenceCalculatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RecommendationCreated(DomainEvent):
    """Emitted when a new trade recommendation is successfully produced."""

    session_id: str = ""
    opportunity_id: str = ""
    recommendation: str = ""
    confidence: float = 0.0
    quality: str = ""
    timestamp: str = ""
    # Legacy DecisionDepartment fields
    symbol: str | None = None
    direction: str | None = None
    entry_price: float | None = None
    stop_loss: float | None = None
    target_price: float | None = None
    reason: str | None = None

    event_name: str = Field(default="RecommendationCreated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        # Map legacy decision field onto recommendation when present
        if "recommendation" not in values and "direction" in values:
            values["recommendation"] = values.get("direction", "")
        values["payload"] = RecommendationCreatedPayload(
            **{k: values[k] for k in RecommendationCreatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RecommendationRejected(DomainEvent):
    """Emitted when decision engine rejects an opportunity."""

    session_id: str
    opportunity_id: str
    reason: str
    timestamp: str

    event_name: str = Field(default="RecommendationRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RecommendationRejectedPayload(
            **{k: values[k] for k in RecommendationRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class DecisionCompleted(DomainEvent):
    """Emitted when decision evaluation wraps up.

    Supports both modern coordinator fields (session_id/opportunity_id/recommendation)
    and legacy department fields (symbol/decision/reasons).
    """

    session_id: str = ""
    opportunity_id: str = ""
    recommendation: str = ""
    confidence: float = 0.0
    timestamp: str = ""
    symbol: str | None = None
    decision: str | None = None
    reasons: list[str] | None = None

    event_name: str = Field(default="DecisionCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        if not values.get("recommendation") and values.get("decision"):
            values["recommendation"] = values["decision"]
        if not values.get("opportunity_id") and values.get("correlation_id"):
            values["opportunity_id"] = str(values["correlation_id"])
        if not values.get("session_id") and values.get("correlation_id"):
            values["session_id"] = str(values["correlation_id"])
        values["payload"] = DecisionCompletedPayload(
            **{k: values[k] for k in DecisionCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values
