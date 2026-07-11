"""RabbitMQ domain events published by the Execution Engine."""

from __future__ import annotations

from uuid import UUID
from pydantic import Field

from backend.app.shared.events.domain_event import DomainEvent


class ExecutionStarted(DomainEvent):
    """Fired when an execution session is successfully created and registered."""

    event_name: str = Field(default="ExecutionStarted")
    source_module: str = Field(default="execution")
    execution_id: UUID


class OrderSubmitted(DomainEvent):
    """Fired when an order is about to be sent to the broker."""

    event_name: str = Field(default="OrderSubmitted")
    source_module: str = Field(default="execution")
    execution_id: UUID


class OrderAccepted(DomainEvent):
    """Fired when the broker acknowledges order receipt in PENDING status."""

    event_name: str = Field(default="OrderAccepted")
    source_module: str = Field(default="execution")
    execution_id: UUID


class OrderPartiallyFilled(DomainEvent):
    """Fired when a partial fill is processed."""

    event_name: str = Field(default="OrderPartiallyFilled")
    source_module: str = Field(default="execution")
    execution_id: UUID
    average_price: float
    filled_quantity: int


class OrderFilled(DomainEvent):
    """Fired when an order is fully filled."""

    event_name: str = Field(default="OrderFilled")
    source_module: str = Field(default="execution")
    execution_id: UUID
    average_price: float
    filled_quantity: int


class OrderRejected(DomainEvent):
    """Fired when an order is rejected by broker/exchange."""

    event_name: str = Field(default="OrderRejected")
    source_module: str = Field(default="execution")
    execution_id: UUID
    reason: str


class BrokerOrderUpdated(DomainEvent):
    """Fired when the broker reports an order status update."""

    event_name: str = Field(default="BrokerOrderUpdated")
    source_module: str = Field(default="execution")
    broker_order_id: str
    status: str
    filled_quantity: int
    price: float
    average_price: float = 0.0


class BrokerTradeUpdated(DomainEvent):
    """Fired when a trade fill event occurs at the broker."""

    event_name: str = Field(default="BrokerTradeUpdated")
    source_module: str = Field(default="execution")
    broker_order_id: str
    fill_price: float
    fill_quantity: int
