"""Decision events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class RecommendationCreatedPayload(BaseModel):
    """Payload for RecommendationCreated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    direction: str
    entry_price: float
    stop_loss: float | None
    target_price: float | None
    confidence: float
    reason: str


class RecommendationRejectedPayload(BaseModel):
    """Payload for RecommendationRejected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    direction: str
    rejection_reason: str
    confidence: float


class ConfidenceCalculatedPayload(BaseModel):
    """Payload for ConfidenceCalculated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    confidence_score: float
    factors: list[str]
    weight_map: dict[str, float]


class DecisionCompletedPayload(BaseModel):
    """Payload for DecisionCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    decision: str
    confidence: float
    reasons: list[str]


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "decision"


class RecommendationCreated(DomainEvent):
    """Emitted when a trade recommendation is created."""

    symbol: str
    direction: str
    entry_price: float
    stop_loss: float | None
    target_price: float | None
    confidence: float
    reason: str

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
    """Emitted when a recommendation is rejected (e.g., low confidence)."""

    symbol: str
    direction: str
    rejection_reason: str
    confidence: float

    event_name: str = Field(default="RecommendationRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RecommendationRejectedPayload(
            **{k: values[k] for k in RecommendationRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ConfidenceCalculated(DomainEvent):
    """Emitted when the confidence score for a trade idea is calculated."""

    symbol: str
    confidence_score: float
    factors: list[str]
    weight_map: dict[str, float]

    event_name: str = Field(default="ConfidenceCalculated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ConfidenceCalculatedPayload(
            **{k: values[k] for k in ConfidenceCalculatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class DecisionCompleted(DomainEvent):
    """Emitted when the decision module finishes its analysis."""

    symbol: str
    decision: str
    confidence: float
    reasons: list[str]

    event_name: str = Field(default="DecisionCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = DecisionCompletedPayload(
            **{k: values[k] for k in DecisionCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values
