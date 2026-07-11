"""Research analysis events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class TrendAnalysisCompletedPayload(BaseModel):
    """Payload for TrendAnalysisCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    trend_direction: str
    strength: float
    confidence: float


class MomentumAnalysisCompletedPayload(BaseModel):
    """Payload for MomentumAnalysisCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    momentum_signal: str
    rsi_value: float
    macd_signal: float
    confidence: float


class VolumeAnalysisCompletedPayload(BaseModel):
    """Payload for VolumeAnalysisCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    volume_profile: str
    relative_volume: float
    volume_trend: str
    confidence: float


class PriceActionAnalysisCompletedPayload(BaseModel):
    """Payload for PriceActionAnalysisCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    pattern: str | None
    support: float
    resistance: float
    confidence: float


class OptionsChainAnalysisCompletedPayload(BaseModel):
    """Payload for OptionsChainAnalysisCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    max_pain: float
    put_call_ratio: float
    oi_concentration_side: str
    sentiment: str
    confidence: float


class ResearchCompletedPayload(BaseModel):
    """Payload for ResearchCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    analyses_completed: list[str]
    overall_signal: str
    overall_confidence: float


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "research"


class TrendAnalysisCompleted(DomainEvent):
    """Emitted after trend analysis finishes for a symbol."""

    symbol: str
    timeframe: str
    trend_direction: str
    strength: float
    confidence: float

    event_name: str = Field(default="TrendAnalysisCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TrendAnalysisCompletedPayload(
            **{k: values[k] for k in TrendAnalysisCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class MomentumAnalysisCompleted(DomainEvent):
    """Emitted after momentum analysis finishes."""

    symbol: str
    timeframe: str
    momentum_signal: str
    rsi_value: float
    macd_signal: float
    confidence: float

    event_name: str = Field(default="MomentumAnalysisCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = MomentumAnalysisCompletedPayload(
            **{k: values[k] for k in MomentumAnalysisCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class VolumeAnalysisCompleted(DomainEvent):
    """Emitted after volume analysis finishes."""

    symbol: str
    timeframe: str
    volume_profile: str
    relative_volume: float
    volume_trend: str
    confidence: float

    event_name: str = Field(default="VolumeAnalysisCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = VolumeAnalysisCompletedPayload(
            **{k: values[k] for k in VolumeAnalysisCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class PriceActionAnalysisCompleted(DomainEvent):
    """Emitted after price-action analysis finishes."""

    symbol: str
    timeframe: str
    pattern: str | None
    support: float
    resistance: float
    confidence: float

    event_name: str = Field(default="PriceActionAnalysisCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PriceActionAnalysisCompletedPayload(
            **{
                k: values[k]
                for k in PriceActionAnalysisCompletedPayload.model_fields
                if k in values
            },
        ).model_dump()
        return values


class OptionsChainAnalysisCompleted(DomainEvent):
    """Emitted after options-chain analysis finishes."""

    symbol: str
    max_pain: float
    put_call_ratio: float
    oi_concentration_side: str
    sentiment: str
    confidence: float

    event_name: str = Field(default="OptionsChainAnalysisCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OptionsChainAnalysisCompletedPayload(
            **{
                k: values[k]
                for k in OptionsChainAnalysisCompletedPayload.model_fields
                if k in values
            },
        ).model_dump()
        return values


class ResearchCompleted(DomainEvent):
    """Emitted when all research analyses are complete for a symbol."""

    symbol: str
    analyses_completed: list[str]
    overall_signal: str
    overall_confidence: float

    event_name: str = Field(default="ResearchCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ResearchCompletedPayload(
            **{k: values[k] for k in ResearchCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ResearchRequestedPayload(BaseModel):
    """Payload for ResearchRequested."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str


class ResearchRequested(DomainEvent):
    """Emitted when the AI Governor requests a new research report for a signal."""

    symbol: str
    timeframe: str

    event_name: str = Field(default="ResearchRequested")
    source_module: str = Field(default="governor")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ResearchRequestedPayload(
            **{k: values[k] for k in ResearchRequestedPayload.model_fields if k in values},
        ).model_dump()
        return values


# ── New Multi-Agent Research Department Events ──────────────────────────────

class ResearchStartedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    opportunity_id: str
    selected_agents: list[str]
    timestamp: str


class ResearchStarted(DomainEvent):
    """Emitted when a multi-agent research session starts."""
    session_id: str
    opportunity_id: str
    selected_agents: list[str]
    timestamp: str

    event_name: str = Field(default="ResearchStarted")
    source_module: str = Field(default="research")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ResearchStartedPayload(
            **{k: values[k] for k in ResearchStartedPayload.model_fields if k in values},
        ).model_dump()
        return values


class AgentStartedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    agent_name: str
    timestamp: str


class AgentStarted(DomainEvent):
    """Emitted when a research agent execution is scheduled."""
    session_id: str
    agent_name: str
    timestamp: str

    event_name: str = Field(default="AgentStarted")
    source_module: str = Field(default="research")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = AgentStartedPayload(
            **{k: values[k] for k in AgentStartedPayload.model_fields if k in values},
        ).model_dump()
        return values


class AgentCompletedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    agent_name: str
    finding: str
    confidence: float
    timestamp: str


class AgentCompleted(DomainEvent):
    """Emitted when a research agent completes successfully."""
    session_id: str
    agent_name: str
    finding: str
    confidence: float
    timestamp: str

    event_name: str = Field(default="AgentCompleted")
    source_module: str = Field(default="research")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = AgentCompletedPayload(
            **{k: values[k] for k in AgentCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class EvidenceCreatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    agent_name: str
    finding: str
    confidence: float
    weight: float
    importance: str
    reasoning: str
    timestamp: str


class EvidenceCreated(DomainEvent):
    """Emitted when a verified evidence object is structured."""
    session_id: str
    agent_name: str
    finding: str
    confidence: float
    weight: float
    importance: str
    reasoning: str
    timestamp: str

    event_name: str = Field(default="EvidenceCreated")
    source_module: str = Field(default="research")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = EvidenceCreatedPayload(
            **{k: values[k] for k in EvidenceCreatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class EvidenceGraphCompletedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    timestamp: str


class EvidenceGraphCompleted(DomainEvent):
    """Emitted when nodes and relationship links have been resolved."""
    session_id: str
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    timestamp: str

    event_name: str = Field(default="EvidenceGraphCompleted")
    source_module: str = Field(default="research")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = EvidenceGraphCompletedPayload(
            **{k: values[k] for k in EvidenceGraphCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values

