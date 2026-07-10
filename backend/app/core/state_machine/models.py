"""State-machine domain models."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class SystemState(StrEnum):
    """Workflow states for the SmartBuy trading lifecycle."""

    INITIALIZATION = "INITIALIZATION"
    PRE_MARKET = "PRE_MARKET"
    MARKET_ANALYSIS = "MARKET_ANALYSIS"
    SIGNAL_CANDIDATE = "SIGNAL_CANDIDATE"
    RESEARCH_COMPLETE = "RESEARCH_COMPLETE"
    DECISION_PENDING = "DECISION_PENDING"
    RISK_VALIDATION = "RISK_VALIDATION"
    CONSTITUTION_VALIDATION = "CONSTITUTION_VALIDATION"
    USER_APPROVAL = "USER_APPROVAL"
    ORDER_EXECUTION = "ORDER_EXECUTION"
    POSITION_ACTIVE = "POSITION_ACTIVE"
    POSITION_MANAGEMENT = "POSITION_MANAGEMENT"
    POSITION_EXIT = "POSITION_EXIT"
    POST_TRADE_ANALYSIS = "POST_TRADE_ANALYSIS"


class StateTransition(BaseModel):
    """A persisted workflow state transition."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    transition_id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    correlation_id: UUID
    previous_state: SystemState
    next_state: SystemState
    trigger_event: str
    initiating_module: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = Field(default_factory=dict)
