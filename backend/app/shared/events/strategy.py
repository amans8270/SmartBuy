"""Strategy signal events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


class SignalDetectedPayload(BaseModel):
    """Payload for SignalDetected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    signal_type: str
    ltp: float
    timestamp: str


class SignalDetected(DomainEvent):
    """Emitted when a strategy engine detects a valid trade setup candidate."""

    symbol: str
    timeframe: str
    signal_type: str
    ltp: float
    timestamp: str

    event_name: str = Field(default="SignalDetected")
    source_module: str = Field(default="strategy")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = SignalDetectedPayload(
            **{k: values[k] for k in SignalDetectedPayload.model_fields if k in values},
        ).model_dump()
        return values


# ── Payload Models ──────────────────────────────────────────────────────────

class StrategiesEvaluatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    evaluation_count: int
    timestamp: str


class StrategyEligiblePayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    strategy_id: str
    strategy_name: str
    score: float
    timestamp: str


class StrategyRejectedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    strategy_id: str
    strategy_name: str
    reasons: list[str]
    timestamp: str


class StrategyRankingUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    rankings: list[dict[str, Any]]
    timestamp: str


class EligibleStrategyListCreatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    strategies: list[str]
    timestamp: str


# ── Event Classes ───────────────────────────────────────────────────────────

class StrategiesEvaluated(DomainEvent):
    """Emitted when a batch of strategy rules has been run."""
    symbol: str
    timeframe: str
    evaluation_count: int
    timestamp: str

    event_name: str = Field(default="StrategiesEvaluated")
    source_module: str = Field(default="strategy_engine")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StrategiesEvaluatedPayload(
            **{k: values[k] for k in StrategiesEvaluatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class StrategyEligible(DomainEvent):
    """Emitted when a strategy passes all filters and becomes eligible."""
    strategy_id: str
    strategy_name: str
    score: float
    timestamp: str

    event_name: str = Field(default="StrategyEligible")
    source_module: str = Field(default="strategy_engine")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StrategyEligiblePayload(
            **{k: values[k] for k in StrategyEligiblePayload.model_fields if k in values},
        ).model_dump()
        return values


class StrategyRejected(DomainEvent):
    """Emitted when a strategy is filtered out or fails prerequisites."""
    strategy_id: str
    strategy_name: str
    reasons: list[str]
    timestamp: str

    event_name: str = Field(default="StrategyRejected")
    source_module: str = Field(default="strategy_engine")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StrategyRejectedPayload(
            **{k: values[k] for k in StrategyRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class StrategyRankingUpdated(DomainEvent):
    """Emitted when ranked strategy rankings list changes."""
    symbol: str
    timeframe: str
    rankings: list[dict[str, Any]]
    timestamp: str

    event_name: str = Field(default="StrategyRankingUpdated")
    source_module: str = Field(default="strategy_engine")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StrategyRankingUpdatedPayload(
            **{k: values[k] for k in StrategyRankingUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class EligibleStrategyListCreated(DomainEvent):
    """Emitted when final list of active strategies is constructed."""
    symbol: str
    timeframe: str
    strategies: list[str]
    timestamp: str

    event_name: str = Field(default="EligibleStrategyListCreated")
    source_module: str = Field(default="strategy_engine")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = EligibleStrategyListCreatedPayload(
            **{k: values[k] for k in EligibleStrategyListCreatedPayload.model_fields if k in values},
        ).model_dump()
        return values

