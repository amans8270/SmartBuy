"""Machine-learning / post-trade learning events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class TradeRecordedPayload(BaseModel):
    """Payload for TradeRecorded."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    trade_id: UUID
    symbol: str
    direction: str
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    outcome: str


class DatasetUpdatedPayload(BaseModel):
    """Payload for DatasetUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    dataset_name: str
    records_added: int
    total_records: int
    last_updated: str


class AgentScoreUpdatedPayload(BaseModel):
    """Payload for AgentScoreUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    agent_name: str
    metric: str
    old_score: float
    new_score: float
    period: str


class ReplayGeneratedPayload(BaseModel):
    """Payload for ReplayGenerated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    replay_id: UUID
    trade_id: UUID
    symbol: str
    decisions_replayed: int
    outcome: str


class PostTradeAnalysisCompletedPayload(BaseModel):
    """Payload for PostTradeAnalysisCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    trade_id: UUID
    symbol: str
    entry_decision_correct: bool
    exit_decision_correct: bool
    lessons_learned: list[str]


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "learning"


class TradeRecorded(DomainEvent):
    """Emitted when a completed trade is persisted for learning."""

    trade_id: UUID
    symbol: str
    direction: str
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    outcome: str

    event_name: str = Field(default="TradeRecorded")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TradeRecordedPayload(
            **{k: values[k] for k in TradeRecordedPayload.model_fields if k in values},
        ).model_dump()
        return values


class DatasetUpdated(DomainEvent):
    """Emitted when a training dataset is updated."""

    dataset_name: str
    records_added: int
    total_records: int
    last_updated: str

    event_name: str = Field(default="DatasetUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = DatasetUpdatedPayload(
            **{k: values[k] for k in DatasetUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class AgentScoreUpdated(DomainEvent):
    """Emitted when an agent's performance metric changes."""

    agent_name: str
    metric: str
    old_score: float
    new_score: float
    period: str

    event_name: str = Field(default="AgentScoreUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = AgentScoreUpdatedPayload(
            **{k: values[k] for k in AgentScoreUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ReplayGenerated(DomainEvent):
    """Emitted when a trade replay is generated for analysis."""

    replay_id: UUID
    trade_id: UUID
    symbol: str
    decisions_replayed: int
    outcome: str

    event_name: str = Field(default="ReplayGenerated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ReplayGeneratedPayload(
            **{k: values[k] for k in ReplayGeneratedPayload.model_fields if k in values},
        ).model_dump()
        return values


class PostTradeAnalysisCompleted(DomainEvent):
    """Emitted when post-trade analysis is finished."""

    trade_id: UUID
    symbol: str
    entry_decision_correct: bool
    exit_decision_correct: bool
    lessons_learned: list[str]

    event_name: str = Field(default="PostTradeAnalysisCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PostTradeAnalysisCompletedPayload(
            **{k: values[k] for k in PostTradeAnalysisCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values
