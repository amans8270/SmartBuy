"""Event publisher wrapper emitting Execution lifecycle events to RabbitMQ."""

from __future__ import annotations

from uuid import UUID

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.execution.events.events import (
    ExecutionStarted,
    OrderAccepted,
    OrderFilled,
    OrderPartiallyFilled,
    OrderRejected,
    OrderSubmitted,
)
from backend.app.shared.events.execution import ExecutionCompleted, ExecutionFailed

logger = structlog.get_logger(__name__)


class ExecutionPublisher:
    """Publishes Execution module domain events onto the application's central RabbitMQ exchange."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._publisher = event_publisher

    async def publish_started(self, execution_id: UUID, correlation_id: UUID) -> None:
        """Publish ExecutionStarted event."""
        event = ExecutionStarted(execution_id=execution_id, correlation_id=correlation_id)
        await self._publisher.publish(event)
        logger.info("execution_started_event_published", execution_id=str(execution_id))

    async def publish_submitted(self, execution_id: UUID, correlation_id: UUID) -> None:
        """Publish OrderSubmitted event."""
        event = OrderSubmitted(execution_id=execution_id, correlation_id=correlation_id)
        await self._publisher.publish(event)
        logger.info("order_submitted_event_published", execution_id=str(execution_id))

    async def publish_accepted(self, execution_id: UUID, correlation_id: UUID) -> None:
        """Publish OrderAccepted event."""
        event = OrderAccepted(execution_id=execution_id, correlation_id=correlation_id)
        await self._publisher.publish(event)
        logger.info("order_accepted_event_published", execution_id=str(execution_id))

    async def publish_partially_filled(
        self, execution_id: UUID, correlation_id: UUID, average_price: float, filled_quantity: int
    ) -> None:
        """Publish OrderPartiallyFilled event."""
        event = OrderPartiallyFilled(
            execution_id=execution_id,
            correlation_id=correlation_id,
            average_price=average_price,
            filled_quantity=filled_quantity,
        )
        await self._publisher.publish(event)
        logger.info("order_partially_filled_event_published", execution_id=str(execution_id))

    async def publish_filled(
        self, execution_id: UUID, correlation_id: UUID, average_price: float, filled_quantity: int
    ) -> None:
        """Publish OrderFilled event."""
        event = OrderFilled(
            execution_id=execution_id,
            correlation_id=correlation_id,
            average_price=average_price,
            filled_quantity=filled_quantity,
        )
        await self._publisher.publish(event)
        logger.info("order_filled_event_published", execution_id=str(execution_id))

    async def publish_rejected(self, execution_id: UUID, correlation_id: UUID, reason: str) -> None:
        """Publish OrderRejected event."""
        event = OrderRejected(execution_id=execution_id, correlation_id=correlation_id, reason=reason)
        await self._publisher.publish(event)
        logger.info("order_rejected_event_published", execution_id=str(execution_id))

    async def publish_completed(self, execution_id: UUID, correlation_id: UUID) -> None:
        """Publish ExecutionCompleted event for OMS/Position tracking."""
        event = ExecutionCompleted(
            correlation_id=correlation_id,
            symbol="UNKNOWN",  # Coordinator/Position layer resolves symbol or we default
            order_id=execution_id,
            direction="BUY",  # Fallback direction
            filled_quantity=0,
            filled_price=0.0,
            status="FILLED",
        )
        await self._publisher.publish(event)
        logger.info("execution_completed_event_published", execution_id=str(execution_id))

    async def publish_failed(self, execution_id: UUID, correlation_id: UUID, reason: str) -> None:
        """Publish ExecutionFailed event."""
        event = ExecutionFailed(
            correlation_id=correlation_id,
            symbol="UNKNOWN",
            reason=reason,
        )
        await self._publisher.publish(event)
        logger.info("execution_failed_event_published", execution_id=str(execution_id))
