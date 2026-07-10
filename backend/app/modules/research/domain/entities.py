"""Research domain entities."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class TrendResult(BaseModel):
    """Result of trend analysis."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    direction: str
    strength: float
    ema_alignment: str


class MomentumResult(BaseModel):
    """Result of momentum analysis."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rsi_value: float
    macd_signal: float
    overbought_oversold: str


class OptionsResult(BaseModel):
    """Result of options chain analysis."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    pcr_value: float
    max_pain: float
    oi_concentration: str


class PriceActionResult(BaseModel):
    """Result of price action analysis."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    structure: str
    nearest_support: float
    nearest_resistance: float


class ResearchReport(BaseModel):
    """Structured report outputted by the Research Department."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    report_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    overall_bias: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    confidence_score: float
    trend_analysis: TrendResult
    momentum_analysis: MomentumResult
    options_analysis: OptionsResult
    price_action_analysis: PriceActionResult
    supporting_evidence: list[str]
    conflicting_evidence: list[str]
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
