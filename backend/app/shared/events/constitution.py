"""Constitution / rule enforcement events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class ConstitutionApprovedPayload(BaseModel):
    """Payload for ConstitutionApproved."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    direction: str
    rules_checked: list[str]


class ConstitutionRejectedPayload(BaseModel):
    """Payload for ConstitutionRejected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    direction: str
    violated_rule: str
    violation_details: str


class RuleViolationDetectedPayload(BaseModel):
    """Payload for RuleViolationDetected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule_name: str
    symbol: str
    details: str
    severity: str


class WorkflowViolationDetectedPayload(BaseModel):
    """Payload for WorkflowViolationDetected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    workflow_id: str
    current_state: str
    expected_state: str
    details: str


class PositionViolationDetectedPayload(BaseModel):
    """Payload for PositionViolationDetected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    violation_type: str
    current_value: float
    allowed_value: float
    details: str


class TradingWindowViolationDetectedPayload(BaseModel):
    """Payload for TradingWindowViolationDetected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    window_name: str
    action_attempted: str
    reason: str


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "constitution"


class ConstitutionApproved(DomainEvent):
    """Emitted when a trade passes all constitutional rules."""

    symbol: str
    direction: str
    rules_checked: list[str]

    event_name: str = Field(default="ConstitutionApproved")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ConstitutionApprovedPayload(
            **{k: values[k] for k in ConstitutionApprovedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ConstitutionRejected(DomainEvent):
    """Emitted when a trade violates a constitutional rule."""

    symbol: str
    direction: str
    violated_rule: str
    violation_details: str

    event_name: str = Field(default="ConstitutionRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ConstitutionRejectedPayload(
            **{k: values[k] for k in ConstitutionRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RuleViolationDetected(DomainEvent):
    """Emitted when any rule violation is detected."""

    rule_name: str
    symbol: str
    details: str
    severity: str

    event_name: str = Field(default="RuleViolationDetected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RuleViolationDetectedPayload(
            **{k: values[k] for k in RuleViolationDetectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class WorkflowViolationDetected(DomainEvent):
    """Emitted when a state-machine workflow violation occurs."""

    workflow_id: str
    current_state: str
    expected_state: str
    details: str

    event_name: str = Field(default="WorkflowViolationDetected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = WorkflowViolationDetectedPayload(
            **{k: values[k] for k in WorkflowViolationDetectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class PositionViolationDetected(DomainEvent):
    """Emitted when a position limit is breached."""

    symbol: str
    violation_type: str
    current_value: float
    allowed_value: float
    details: str

    event_name: str = Field(default="PositionViolationDetected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PositionViolationDetectedPayload(
            **{k: values[k] for k in PositionViolationDetectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TradingWindowViolationDetected(DomainEvent):
    """Emitted when trading is attempted outside an allowed window."""

    window_name: str
    action_attempted: str
    reason: str

    event_name: str = Field(default="TradingWindowViolationDetected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TradingWindowViolationDetectedPayload(
            **{
                k: values[k]
                for k in TradingWindowViolationDetectedPayload.model_fields
                if k in values
            },
        ).model_dump()
        return values
