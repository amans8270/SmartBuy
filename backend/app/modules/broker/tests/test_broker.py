"""Broker engine unit tests."""

import pytest
from uuid import uuid4

from backend.app.modules.broker.domain.entities import (
    BrokerOrder,
    FundsResponse,
    OrderResponse,
    OrderSide,
    OrderStatus,
    OrderType,
)
from backend.app.modules.broker.connections.mock_broker import MockBrokerConnection


class TestBrokerEntities:
    """Tests for broker domain models."""

    def test_broker_order_creation(self) -> None:
        order = BrokerOrder(
            correlation_id=uuid4(),
            symbol="NIFTY24500CE",
            direction=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=50,
            price=150.0,
        )
        assert order.status == OrderStatus.PENDING
        assert order.filled_quantity == 0
        assert order.tag == "SmartBuy"

    def test_order_response(self) -> None:
        resp = OrderResponse(
            broker_order_id="MOCK-ABC123",
            status=OrderStatus.FILLED,
            message="ok",
        )
        assert resp.status == OrderStatus.FILLED

    def test_funds_response(self) -> None:
        funds = FundsResponse(
            available_cash=90_000.0,
            used_margin=10_000.0,
            total_balance=100_000.0,
        )
        assert funds.available_cash == 90_000.0

    def test_order_enums(self) -> None:
        assert OrderType.MARKET == "MARKET"
        assert OrderSide.BUY == "BUY"
        assert OrderStatus.FILLED == "FILLED"


class TestMockBrokerConnection:
    """Tests for the mock broker."""

    @pytest.mark.asyncio
    async def test_place_market_order(self) -> None:
        broker = MockBrokerConnection(initial_balance=100_000.0)
        order = BrokerOrder(
            correlation_id=uuid4(),
            symbol="NIFTY24500CE",
            direction=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=50,
            price=150.0,
        )
        resp = await broker.place_order(order)
        assert resp.status == OrderStatus.FILLED
        assert resp.broker_order_id.startswith("MOCK-")

    @pytest.mark.asyncio
    async def test_place_sl_order_stays_open(self) -> None:
        broker = MockBrokerConnection()
        order = BrokerOrder(
            correlation_id=uuid4(),
            symbol="NIFTY24500CE",
            direction=OrderSide.SELL,
            order_type=OrderType.SL,
            quantity=50,
            trigger_price=130.0,
        )
        resp = await broker.place_order(order)
        assert resp.status == OrderStatus.OPEN

    @pytest.mark.asyncio
    async def test_force_reject(self) -> None:
        broker = MockBrokerConnection()
        broker.set_force_reject(True)
        order = BrokerOrder(
            correlation_id=uuid4(),
            symbol="NIFTY",
            direction=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=50,
        )
        resp = await broker.place_order(order)
        assert resp.status == OrderStatus.REJECTED

    @pytest.mark.asyncio
    async def test_get_funds(self) -> None:
        broker = MockBrokerConnection(initial_balance=200_000.0)
        funds = await broker.get_funds()
        assert funds.total_balance == 200_000.0
        assert funds.available_cash == 200_000.0

    @pytest.mark.asyncio
    async def test_cancel_order(self) -> None:
        broker = MockBrokerConnection()
        order = BrokerOrder(
            correlation_id=uuid4(),
            symbol="NIFTY",
            direction=OrderSide.BUY,
            order_type=OrderType.SL,
            quantity=50,
        )
        resp = await broker.place_order(order)
        cancelled = await broker.cancel_order(resp.broker_order_id)
        assert cancelled is True
        status = await broker.get_order_status(resp.broker_order_id)
        assert status == OrderStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_get_order_status_unknown(self) -> None:
        broker = MockBrokerConnection()
        status = await broker.get_order_status("NONEXISTENT")
        assert status == OrderStatus.PENDING
