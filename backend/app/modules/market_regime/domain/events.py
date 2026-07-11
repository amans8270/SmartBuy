"""Market regime domain events."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field, model_validator
from backend.app.shared.events.domain_event import DomainEvent


# ── Payload Models ──────────────────────────────────────────────────────────

class RegimeChangedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    old_regime: str
    new_regime: str
    timestamp: str


class RegimeConfidenceUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    confidence: float
    timestamp: str


class MarketQualityUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    score: float
    grade: str
    timestamp: str


class TrendChangedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    old_trend: str
    new_trend: str
    timestamp: str


class VolatilityChangedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    old_volatility: str
    new_volatility: str
    timestamp: str


class LiquidityChangedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    old_liquidity: str
    new_liquidity: str
    timestamp: str


# ── Event Classes ───────────────────────────────────────────────────────────

class RegimeChanged(DomainEvent):
    """Emitted when the detected market regime changes for a symbol/timeframe."""
    symbol: str
    timeframe: str
    old_regime: str
    new_regime: str
    timestamp: str

    event_name: str = Field(default="RegimeChanged")
    source_module: str = Field(default="market_regime")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RegimeChangedPayload(
            **{k: values[k] for k in RegimeChangedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RegimeConfidenceUpdated(DomainEvent):
    """Emitted when the confidence of the current regime changes."""
    symbol: str
    timeframe: str
    confidence: float
    timestamp: str

    event_name: str = Field(default="RegimeConfidenceUpdated")
    source_module: str = Field(default="market_regime")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RegimeConfidenceUpdatedPayload(
            **{k: values[k] for k in RegimeConfidenceUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class MarketQualityUpdated(DomainEvent):
    """Emitted when the market quality composite metric is updated."""
    symbol: str
    timeframe: str
    score: float
    grade: str
    timestamp: str

    event_name: str = Field(default="MarketQualityUpdated")
    source_module: str = Field(default="market_regime")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = MarketQualityUpdatedPayload(
            **{k: values[k] for k in MarketQualityUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TrendChanged(DomainEvent):
    """Emitted when the qualitative trend changes."""
    symbol: str
    timeframe: str
    old_trend: str
    new_trend: str
    timestamp: str

    event_name: str = Field(default="TrendChanged")
    source_module: str = Field(default="market_regime")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TrendChangedPayload(
            **{k: values[k] for k in TrendChangedPayload.model_fields if k in values},
        ).model_dump()
        return values


class VolatilityChanged(DomainEvent):
    """Emitted when the volatility level changes."""
    symbol: str
    timeframe: str
    old_volatility: str
    new_volatility: str
    timestamp: str

    event_name: str = Field(default="VolatilityChanged")
    source_module: str = Field(default="market_regime")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = VolatilityChangedPayload(
            **{k: values[k] for k in VolatilityChangedPayload.model_fields if k in values},
        ).model_dump()
        return values


class LiquidityChanged(DomainEvent):
    """Emitted when the liquidity grade changes."""
    symbol: str
    timeframe: str
    old_liquidity: str
    new_liquidity: str
    timestamp: str

    event_name: str = Field(default="LiquidityChanged")
    source_module: str = Field(default="market_regime")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = LiquidityChangedPayload(
            **{k: values[k] for k in LiquidityChangedPayload.model_fields if k in values},
        ).model_dump()
        return values
