"""Constitution domain entities."""

from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.core.state_machine import SystemState
from backend.app.modules.constitution.domain.enums import (
    ConstitutionDecision,
    RuleCategory,
)


class TradeRequest(BaseModel):
    """Trade request data required by constitutional validation."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    symbol: str = Field(min_length=1, max_length=32)
    option_type: str = Field(min_length=1, max_length=16)
    action: str = Field(min_length=1, max_length=32)
    product_type: str = Field(min_length=1, max_length=32)
    stop_loss: float | None = Field(default=None)
    is_gap_opening: bool = False
    gap_confirmed: bool = False
    broker_connected: bool = True
    quantity: int | None = Field(default=None, ge=1)
    entry_price: float | None = Field(default=None, gt=0)
    target_price: float | None = Field(default=None, gt=0)

    @field_validator("symbol", "option_type", "action", "product_type")
    @classmethod
    def normalize_uppercase(cls, value: str) -> str:
        """Normalize market vocabulary to uppercase."""

        return value.upper()


class ActivePositionData(BaseModel):
    """Current active position snapshot supplied to validation."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    position_id: UUID
    status: str = Field(min_length=1, max_length=32)
    symbol: str = Field(min_length=1, max_length=32)

    @field_validator("status", "symbol")
    @classmethod
    def normalize_uppercase(cls, value: str) -> str:
        """Normalize position status and symbol."""

        return value.upper()


class RiskAssessmentData(BaseModel):
    """Precomputed risk data supplied to validation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    calculated_quantity: int
    risk_score: float = Field(ge=0)
    daily_loss_remaining: float


class AccountInfo(BaseModel):
    """Account mode and balance supplied to validation."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    balance: float = Field(ge=0)
    mode: str = Field(min_length=1, max_length=16)

    @field_validator("mode")
    @classmethod
    def normalize_mode(cls, value: str) -> str:
        """Normalize account mode while allowing rule-level rejection."""

        return value.upper()


class MarketStatus(BaseModel):
    """Market status supplied to validation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    is_open: bool
    current_time: datetime

    @field_validator("current_time")
    @classmethod
    def ensure_utc(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps and store them as UTC."""

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("current_time must be timezone-aware")
        return value.astimezone(UTC)


class ValidationContext(BaseModel):
    """All input required for synchronous constitutional validation."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    current_system_state: SystemState
    trade_request: TradeRequest | None = None
    active_position: ActivePositionData | None = None
    risk_assessment_data: RiskAssessmentData | None = None
    account_info: AccountInfo | None = None
    market_status: MarketStatus | None = None
    correlation_id: UUID
    request_id: str = Field(max_length=128)


class RuleEvaluation(BaseModel):
    """Single immutable rule evaluation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule_id: str = Field(min_length=1, max_length=128)
    category: RuleCategory
    passed: bool
    reason_code: str | None = Field(default=None, max_length=128)
    message: str


class ConstitutionResult(BaseModel):
    """Aggregated validation result."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision: ConstitutionDecision
    evaluations: list[RuleEvaluation]
    correlation_id: UUID
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("evaluated_at")
    @classmethod
    def ensure_utc(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps and store them as UTC."""

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("evaluated_at must be timezone-aware")
        return value.astimezone(UTC)
