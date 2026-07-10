"""Abstract broker connection interface."""

from abc import ABC, abstractmethod

from backend.app.modules.broker.domain.entities import (
    BrokerOrder,
    FundsResponse,
    OrderResponse,
    OrderStatus,
)


class BrokerConnection(ABC):
    """Abstract interface for broker connectivity."""

    @abstractmethod
    async def place_order(self, order: BrokerOrder) -> OrderResponse:
        """Submit an order to the broker."""

    @abstractmethod
    async def get_order_status(self, broker_order_id: str) -> OrderStatus:
        """Query the status of a placed order."""

    @abstractmethod
    async def cancel_order(self, broker_order_id: str) -> bool:
        """Cancel an open order. Returns True if successful."""

    @abstractmethod
    async def get_funds(self) -> FundsResponse:
        """Query the account's available funds."""
