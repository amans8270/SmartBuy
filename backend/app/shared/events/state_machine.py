"""State machine lifecycle events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class StateEnteredPayload(BaseModel):
    """Payload for StateEntered."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    workflow_id: str
    state_name: str
    context: dict[str, Any] = Field(default_factory=dict)


class StateExitedPayload(BaseModel):
    """Payload for StateExited."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    workflow_id: str
    state_name: str
    duration_ms: float


class TransitionRejectedPayload(BaseModel):
    """Payload for TransitionRejected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    workflow_id: str
    from_state: str
    to_state: str
    reason: str


class StateFailedPayload(BaseModel):
    """Payload for StateFailed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    workflow_id: str
    state_name: str
    error_message: str
    error_type: str | None = None


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "state_machine"


class StateEntered(DomainEvent):
    """Emitted when a state machine enters a new state."""

    workflow_id: str
    state_name: str
    context: dict[str, Any] = Field(default_factory=dict)

    event_name: str = Field(default="StateEntered")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StateEnteredPayload(
            **{k: values[k] for k in StateEnteredPayload.model_fields if k in values},
        ).model_dump()
        return values


class StateExited(DomainEvent):
    """Emitted when a state machine exits a state."""

    workflow_id: str
    state_name: str
    duration_ms: float

    event_name: str = Field(default="StateExited")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StateExitedPayload(
            **{k: values[k] for k in StateExitedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TransitionRejected(DomainEvent):
    """Emitted when a state transition is rejected."""

    workflow_id: str
    from_state: str
    to_state: str
    reason: str

    event_name: str = Field(default="TransitionRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TransitionRejectedPayload(
            **{k: values[k] for k in TransitionRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class StateFailed(DomainEvent):
    """Emitted when a state encounters an error."""

    workflow_id: str
    state_name: str
    error_message: str
    error_type: str | None = None

    event_name: str = Field(default="StateFailed")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StateFailedPayload(
            **{k: values[k] for k in StateFailedPayload.model_fields if k in values},
        ).model_dump()
        return values
