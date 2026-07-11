"""Domain entities for the Execution Engine."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field


class ExecutionStatus(str, Enum):
    CREATED = "CREATED"
    VALIDATED = "VALIDATED"
    SUBMITTED = "SUBMITTED"
    PENDING = "PENDING"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


class ExecutionSession(BaseModel):
    execution_id: UUID = Field(default_factory=uuid4)
    trade_id: UUID
    correlation_id: UUID
    status: ExecutionStatus = ExecutionStatus.CREATED
    symbol: str
    direction: str
    quantity: int
    order_type: str
    price: Optional[float] = None
    trigger_price: Optional[float] = None
    retry_count: int = 0
    idempotency_key: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True

    def transition_to(self, new_status: ExecutionStatus) -> ExecutionSession:
        """Create a copy of this session with the status updated."""
        return self.model_copy(
            update={
                "status": new_status,
                "updated_at": datetime.now(UTC),
            }
        )


class ExecutionHistoryItem(BaseModel):
    history_id: UUID = Field(default_factory=uuid4)
    execution_id: UUID
    correlation_id: UUID
    old_status: str
    new_status: str
    transitioned_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class Order(BaseModel):
    order_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    symbol: str
    direction: str
    order_type: str
    quantity: int
    price: float = 0.0
    trigger_price: Optional[float] = None
    broker_order_id: Optional[str] = None
    status: str
    filled_price: Optional[float] = None
    filled_quantity: int = 0
    tag: str = "SmartBuy"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class OrderFill(BaseModel):
    fill_id: UUID = Field(default_factory=uuid4)
    order_id: UUID
    execution_id: UUID
    broker_order_id: str
    fill_price: float
    fill_quantity: int
    filled_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class ExecutionLock(BaseModel):
    lock_id: UUID = Field(default_factory=uuid4)
    execution_id: UUID
    correlation_id: UUID
    acquired_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime

    class Config:
        frozen = True
