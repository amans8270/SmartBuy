"""Execution department unit tests."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.broker.domain.entities import (
    OrderResponse,
    OrderStatus,
)
from backend.app.modules.execution.services.department import ExecutionDepartment


class TestExecutionDepartment:
    """Tests for execution lifecycle."""

    def _make_department(self):
        settings = MagicMock()
        settings.event_max_retries = 3
        settings.event_retry_base_delay_seconds = 1.0
        settings.event_retry_max_delay_seconds = 60.0
        settings.execution_monitor_timeout_seconds = 10.0

        broker = AsyncMock()
        order_repo = AsyncMock()
        publisher = AsyncMock()

        dept = ExecutionDepartment(
            rabbitmq_manager=MagicMock(),
            dead_letter_repository=MagicMock(),
            settings=settings,
            broker_connection=broker,
            order_repository=order_repo,
            event_publisher=publisher,
        )
        return dept, broker, order_repo, publisher

    def _make_event(self, **overrides):
        defaults = dict(
            correlation_id=uuid4(),
            symbol="NIFTY24500CE",
            direction="BUY",
            quantity=100,
            entry_price=150.0,
            stop_loss=130.0,
        )
        defaults.update(overrides)
        event = MagicMock()
        for k, v in defaults.items():
            setattr(event, k, v)
        return event

    @pytest.mark.asyncio
    async def test_successful_execution_with_sl(self) -> None:
        dept, broker, order_repo, publisher = self._make_department()

        # Entry fills, SL opens
        broker.place_order = AsyncMock(side_effect=[
            OrderResponse(broker_order_id="ENTRY-001", status=OrderStatus.FILLED, message="ok"),
            OrderResponse(broker_order_id="SL-001", status=OrderStatus.OPEN, message="SL active"),
        ])

        event = self._make_event()
        await dept.on_execution_requested(event)

        assert order_repo.save.call_count == 2  # entry + SL
        # Should publish ExecutionCompleted (not Failed)
        publisher.publish.assert_called_once()
        published_event = publisher.publish.call_args[0][0]
        assert published_event.event_name == "ExecutionCompleted"

    @pytest.mark.asyncio
    async def test_entry_rejected(self) -> None:
        dept, broker, order_repo, publisher = self._make_department()

        broker.place_order = AsyncMock(return_value=OrderResponse(
            broker_order_id="REJ-001",
            status=OrderStatus.REJECTED,
            message="Insufficient funds",
        ))

        event = self._make_event()
        await dept.on_execution_requested(event)

        # Should publish ExecutionFailed
        publisher.publish.assert_called_once()
        published_event = publisher.publish.call_args[0][0]
        assert published_event.event_name == "ExecutionFailed"

    @pytest.mark.asyncio
    async def test_sl_failure_cancels_entry(self) -> None:
        dept, broker, order_repo, publisher = self._make_department()

        broker.place_order = AsyncMock(side_effect=[
            OrderResponse(broker_order_id="ENTRY-002", status=OrderStatus.FILLED, message="ok"),
            OrderResponse(broker_order_id="SL-002", status=OrderStatus.REJECTED, message="SL rejected"),
        ])
        broker.cancel_order = AsyncMock(return_value=True)

        event = self._make_event()
        await dept.on_execution_requested(event)

        # Entry should be cancelled
        broker.cancel_order.assert_called_once_with("ENTRY-002")
        # Should publish failure
        publisher.publish.assert_called_once()
        published_event = publisher.publish.call_args[0][0]
        assert published_event.event_name == "ExecutionFailed"

    @pytest.mark.asyncio
    async def test_sl_order_placed_before_completion(self) -> None:
        """Verify that ExecutionCompleted is never published without SL."""
        dept, broker, order_repo, publisher = self._make_department()

        call_order = []

        async def track_place_order(order):
            if order.order_type == "MARKET":
                call_order.append("entry")
                return OrderResponse(broker_order_id="E1", status=OrderStatus.FILLED, message="ok")
            else:
                call_order.append("sl")
                return OrderResponse(broker_order_id="S1", status=OrderStatus.OPEN, message="ok")

        broker.place_order = track_place_order

        event = self._make_event()
        await dept.on_execution_requested(event)

        assert call_order == ["entry", "sl"]
        publisher.publish.assert_called_once()
        assert publisher.publish.call_args[0][0].event_name == "ExecutionCompleted"
