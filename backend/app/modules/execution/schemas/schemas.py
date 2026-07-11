"""Schemas and DTOs for the Execution Engine."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class ExecutionSessionDTO(BaseModel):
    execution_id: UUID
    trade_id: UUID
    correlation_id: UUID
    status: str
    symbol: str
    direction: str
    quantity: int
    order_type: str
    price: Optional[float] = None
    trigger_price: Optional[float] = None
    retry_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderDTO(BaseModel):
    order_id: UUID
    correlation_id: UUID
    symbol: str
    direction: str
    order_type: str
    quantity: int
    price: float
    trigger_price: Optional[float] = None
    broker_order_id: Optional[str] = None
    status: str
    filled_price: Optional[float] = None
    filled_quantity: int
    created_at: datetime

    class Config:
        from_attributes = True


class OrderFillDTO(BaseModel):
    fill_id: UUID
    order_id: UUID
    execution_id: UUID
    broker_order_id: str
    fill_price: float
    fill_quantity: int
    filled_at: datetime

    class Config:
        from_attributes = True


class CancelOrderRequest(BaseModel):
    order_id: UUID
    trader_ip: Optional[str] = None


class ModifyOrderRequest(BaseModel):
    order_id: UUID
    new_price: float
    new_quantity: int
    trader_ip: Optional[str] = None


class ExecutionEventDTO(BaseModel):
    execution_id: UUID
    correlation_id: UUID
    event: str
    status: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True
