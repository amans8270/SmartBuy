"""Trade Opportunity events."""

from __future__ import annotations
from typing import Any, List
from pydantic import BaseModel, ConfigDict, Field, model_validator
from backend.app.shared.events.domain_event import DomainEvent


# ── Payload Models ──────────────────────────────────────────────────────────

class OpportunityCreatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    opportunity_id: str
    instrument: str
    option: str
    strategy: str
    score: float
    priority: int
    market_regime: str
    reason: str
    created_at: str


class OpportunityRejectedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    opportunity_id: str
    reason: str
    timestamp: str


class OpportunityUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    opportunity_id: str
    instrument: str
    option: str
    old_status: str
    new_status: str
    timestamp: str


class OpportunityArchivedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    opportunity_id: str
    archived_at: str


class ResearchRequestedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    opportunity_id: str
    instrument: str
    option: str
    priority: int
    score: float
    timestamp: str


# ── Event Classes ───────────────────────────────────────────────────────────

class OpportunityCreated(DomainEvent):
    """Emitted when a new candidate trade opportunity has been identified."""
    opportunity_id: str
    instrument: str
    option: str
    strategy: str
    score: float
    priority: int
    market_regime: str
    reason: str
    created_at: str

    event_name: str = Field(default="OpportunityCreated")
    source_module: str = Field(default="trade_opportunity")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OpportunityCreatedPayload(
            **{k: values[k] for k in OpportunityCreatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OpportunityRejected(DomainEvent):
    """Emitted when a candidate opportunity is rejected by validation or duplicate checks."""
    opportunity_id: str
    reason: str
    timestamp: str

    event_name: str = Field(default="OpportunityRejected")
    source_module: str = Field(default="trade_opportunity")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OpportunityRejectedPayload(
            **{k: values[k] for k in OpportunityRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OpportunityUpdated(DomainEvent):
    """Emitted when an active opportunity lifecycle state transitions."""
    opportunity_id: str
    instrument: str
    option: str
    old_status: str
    new_status: str
    timestamp: str

    event_name: str = Field(default="OpportunityUpdated")
    source_module: str = Field(default="trade_opportunity")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OpportunityUpdatedPayload(
            **{k: values[k] for k in OpportunityUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OpportunityArchived(DomainEvent):
    """Emitted when an opportunity is archived to historical storage."""
    opportunity_id: str
    archived_at: str

    event_name: str = Field(default="OpportunityArchived")
    source_module: str = Field(default="trade_opportunity")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OpportunityArchivedPayload(
            **{k: values[k] for k in OpportunityArchivedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ResearchRequested(DomainEvent):
    """Emitted to request downstream Research AI department evaluation of a candidate opportunity."""
    opportunity_id: str
    instrument: str
    option: str
    priority: int
    score: float
    timestamp: str

    event_name: str = Field(default="ResearchRequested")
    source_module: str = Field(default="trade_opportunity")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ResearchRequestedPayload(
            **{k: values[k] for k in ResearchRequestedPayload.model_fields if k in values},
        ).model_dump()
        return values
