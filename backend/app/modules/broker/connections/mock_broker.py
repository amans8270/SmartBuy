"""Mock broker connection for paper trading and testing."""

import asyncio
from uuid import uuid4

import structlog

from backend.app.modules.broker.domain.entities import (
    BrokerOrder,
    FundsResponse,
    OrderResponse,
    OrderStatus,
)
from backend.app.modules.broker.connections.base import BrokerConnection

logger = structlog.get_logger(__name__)


class MockBrokerConnection(BrokerConnection):
    """Simulated broker for paper trading."""

    def __init__(self, initial_balance: float = 100_000.0) -> None:
        self._balance = initial_balance
        self._used_margin = 0.0
        self._orders: dict[str, OrderStatus] = {}
        self._force_reject = False

    def set_force_reject(self, value: bool) -> None:
        """Force all subsequent orders to be rejected (for testing)."""
        self._force_reject = value

    async def place_order(self, order: BrokerOrder) -> OrderResponse:
        """Simulate order placement."""
        await asyncio.sleep(0.01)  # simulate latency

        if self._force_reject:
            broker_id = f"MOCK-{uuid4().hex[:8].upper()}"
            self._orders[broker_id] = OrderStatus.REJECTED
            logger.info("mock_order_rejected", broker_order_id=broker_id)
            return OrderResponse(
                broker_order_id=broker_id,
                status=OrderStatus.REJECTED,
                message="Force rejected by mock broker",
            )

        broker_id = f"MOCK-{uuid4().hex[:8].upper()}"
        # SL orders stay OPEN; MARKET orders get FILLED immediately
        if order.order_type == "SL":
            self._orders[broker_id] = OrderStatus.OPEN
            status = OrderStatus.OPEN
            message = "SL order placed and active"
        else:
            self._orders[broker_id] = OrderStatus.FILLED
            position_value = (order.price or 0.0) * order.quantity
            self._used_margin += position_value
            status = OrderStatus.FILLED
            message = "Order filled immediately"

        logger.info(
            "mock_order_placed",
            broker_order_id=broker_id,
            symbol=order.symbol,
            direction=order.direction,
            quantity=order.quantity,
            status=status,
        )
        return OrderResponse(
            broker_order_id=broker_id,
            status=status,
            message=message,
        )

    async def get_order_status(self, broker_order_id: str) -> OrderStatus:
        """Return the current status of a mock order."""
        return self._orders.get(broker_order_id, OrderStatus.PENDING)

    async def cancel_order(self, broker_order_id: str) -> bool:
        """Cancel a mock order."""
        if broker_order_id in self._orders:
            self._orders[broker_order_id] = OrderStatus.CANCELLED
            return True
        return False

    async def get_funds(self) -> FundsResponse:
        """Return simulated fund balances."""
        return FundsResponse(
            available_cash=self._balance - self._used_margin,
            used_margin=self._used_margin,
            total_balance=self._balance,
        )
