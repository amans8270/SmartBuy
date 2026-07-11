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
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    recommendation: str
    confidence: float
    quality: str
    timestamp: str


class RecommendationRejectedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    reason: str
    timestamp: str


class DecisionCompletedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    recommendation: str
    confidence: float
    timestamp: str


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
    session_id: str
    opportunity_id: str
    recommendation: str
    confidence: float
    quality: str
    timestamp: str

    event_name: str = Field(default="RecommendationCreated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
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
    """Emitted when decision evaluation wraps up."""
    session_id: str
    opportunity_id: str
    recommendation: str
    confidence: float
    timestamp: str

    event_name: str = Field(default="DecisionCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = DecisionCompletedPayload(
            **{k: values[k] for k in DecisionCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values
