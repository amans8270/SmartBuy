"""Debate Engine events (SB-EVT-002)."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent

_SOURCE_MODULE = "debate_engine"


# ── Payload Models ─────────────────────────────────────────────────────────

class DebateStartedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    timestamp: str


class CaseCompletedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    stance: str
    confidence: float
    timestamp: str


class DebateCompletedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    outcome: str
    strength: float
    timestamp: str


# ── Event Classes ──────────────────────────────────────────────────────────

class DebateStarted(DomainEvent):
    """Emitted when the adversarial debate session begins."""
    session_id: str
    opportunity_id: str
    timestamp: str

    event_name: str = Field(default="DebateStarted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = DebateStartedPayload(
            **{k: values[k] for k in DebateStartedPayload.model_fields if k in values},
        ).model_dump()
        return values


class BullCaseCompleted(DomainEvent):
    """Emitted when the Bull Stance agent completes analysis."""
    session_id: str
    stance: str = "BULL"
    confidence: float
    timestamp: str

    event_name: str = Field(default="BullCaseCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = CaseCompletedPayload(
            **{k: values[k] for k in CaseCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class BearCaseCompleted(DomainEvent):
    """Emitted when the Bear Stance agent completes analysis."""
    session_id: str
    stance: str = "BEAR"
    confidence: float
    timestamp: str

    event_name: str = Field(default="BearCaseCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = CaseCompletedPayload(
            **{k: values[k] for k in CaseCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RiskCaseCompleted(DomainEvent):
    """Emitted when the Risk Stance agent completes analysis."""
    session_id: str
    stance: str = "RISK"
    confidence: float
    timestamp: str

    event_name: str = Field(default="RiskCaseCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = CaseCompletedPayload(
            **{k: values[k] for k in CaseCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class DebateCompleted(DomainEvent):
    """Emitted when consensus outcome is resolved and report validated."""
    session_id: str
    opportunity_id: str
    outcome: str
    strength: float
    timestamp: str

    event_name: str = Field(default="DebateCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = DebateCompletedPayload(
            **{k: values[k] for k in DebateCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values
