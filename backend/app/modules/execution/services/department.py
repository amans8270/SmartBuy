"""Execution Department service."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.broker.connections.base import BrokerConnection
from backend.app.modules.broker.domain.entities import (
    BrokerOrder,
    OrderSide,
    OrderStatus,
    OrderType,
)
from backend.app.modules.broker.domain.order_repository import OrderRepository
from backend.app.shared.events.execution import (
    ExecutionCompleted,
    ExecutionFailed,
    ExecutionRequested,
)

logger = structlog.get_logger(__name__)


class ExecutionDepartment(EventSubscriber):
    """Handles order execution lifecycle: entry + stop-loss placement."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        broker_connection: BrokerConnection,
        order_repository: OrderRepository,
        event_publisher: EventPublisher,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="execution",
        )
        self._broker = broker_connection
        self._order_repository = order_repository
        self._event_publisher = event_publisher

    @handle(ExecutionRequested)
    async def on_execution_requested(self, event: ExecutionRequested) -> None:
        """Handle execution request: place entry order, then stop-loss."""
        correlation_id = event.correlation_id

        logger.info(
            "execution_requested",
            correlation_id=str(correlation_id),
            symbol=event.symbol,
            direction=event.direction,
            quantity=event.quantity,
        )

        try:
            # 1. Place entry order (MARKET)
            entry_order = BrokerOrder(
                correlation_id=correlation_id,
                symbol=event.symbol,
                direction=OrderSide(event.direction),
                order_type=OrderType.MARKET,
                quantity=event.quantity,
                price=event.entry_price,
            )

            entry_response = await self._broker.place_order(entry_order)

            # Update order with broker response
            entry_order_saved = entry_order.model_copy(update={
                "broker_order_id": entry_response.broker_order_id,
                "status": entry_response.status,
                "filled_price": event.entry_price if entry_response.status == OrderStatus.FILLED else None,
                "filled_quantity": event.quantity if entry_response.status == OrderStatus.FILLED else 0,
            })
            await self._order_repository.save(entry_order_saved)

            if entry_response.status == OrderStatus.REJECTED:
                await self._publish_failure(
                    correlation_id,
                    event.symbol,
                    f"Entry order rejected: {entry_response.message}",
                )
                return

            if entry_response.status not in (OrderStatus.FILLED, OrderStatus.OPEN):
                await self._publish_failure(
                    correlation_id,
                    event.symbol,
                    f"Unexpected entry order status: {entry_response.status}",
                )
                return

            logger.info(
                "entry_order_placed",
                correlation_id=str(correlation_id),
                broker_order_id=entry_response.broker_order_id,
                status=entry_response.status,
            )

            # 2. Place stop-loss order (MANDATORY before completion)
            sl_direction = OrderSide.SELL if event.direction == "BUY" else OrderSide.BUY
            sl_order = BrokerOrder(
                correlation_id=correlation_id,
                symbol=event.symbol,
                direction=sl_direction,
                order_type=OrderType.SL,
                quantity=event.quantity,
                trigger_price=event.stop_loss,
            )

            sl_response = await self._broker.place_order(sl_order)

            sl_order_saved = sl_order.model_copy(update={
                "broker_order_id": sl_response.broker_order_id,
                "status": sl_response.status,
            })
            await self._order_repository.save(sl_order_saved)

            if sl_response.status not in (OrderStatus.OPEN, OrderStatus.FILLED):
                # SL order failed — this is critical. Cancel entry if possible.
                if entry_response.broker_order_id:
                    await self._broker.cancel_order(entry_response.broker_order_id)
                await self._publish_failure(
                    correlation_id,
                    event.symbol,
                    f"Stop loss order failed: {sl_response.message}. Entry cancelled.",
                )
                return

            logger.info(
                "stop_loss_placed",
                correlation_id=str(correlation_id),
                sl_broker_order_id=sl_response.broker_order_id,
                sl_status=sl_response.status,
            )

            # 3. Both orders successful — publish ExecutionCompleted
            completed = ExecutionCompleted(
                correlation_id=correlation_id,
                symbol=event.symbol,
                order_id=entry_order_saved.order_id,
                direction=event.direction,
                filled_quantity=event.quantity,
                filled_price=event.entry_price,
                status="FILLED",
            )
            await self._event_publisher.publish(completed)

            logger.info(
                "execution_completed",
                correlation_id=str(correlation_id),
                entry_broker_id=entry_response.broker_order_id,
                sl_broker_id=sl_response.broker_order_id,
            )

        except Exception as exc:
            logger.error(
                "execution_failed",
                correlation_id=str(correlation_id),
                error=str(exc),
            )
            await self._publish_failure(correlation_id, event.symbol, str(exc))
            raise

    async def _publish_failure(
        self, correlation_id: UUID, symbol: str, reason: str
    ) -> None:
        """Publish an ExecutionFailed event."""
        event = ExecutionFailed(
            correlation_id=correlation_id,
            symbol=symbol,
            reason=reason,
        )
        await self._event_publisher.publish(event)
        logger.warning(
            "execution_failure_published",
            correlation_id=str(correlation_id),
            reason=reason,
        )
