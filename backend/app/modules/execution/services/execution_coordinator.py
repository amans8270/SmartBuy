"""RabbitMQ coordinator/subscriber consuming execution and market events."""

from __future__ import annotations

from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.execution.domain.entities import ExecutionStatus
from backend.app.modules.execution.events.events import BrokerOrderUpdated, BrokerTradeUpdated
from backend.app.modules.execution.execution_manager.manager import ExecutionManager
from backend.app.modules.execution.order_manager.manager import OrderManager
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.synchronization.sync_service import BrokerSynchronizationService
from backend.app.shared.events.execution import ExecutionRequested
from backend.app.shared.events.market import MarketClosed

logger = structlog.get_logger(__name__)


class ExecutionCoordinator(EventSubscriber):
    """Subscribes to Event Bus and directs incoming execution, fill, and market events to appropriate managers."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        execution_manager: ExecutionManager,
        sync_service: BrokerSynchronizationService,
        order_manager: OrderManager,
        repository: ExecutionRepository,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="execution",
        )
        self._exec_mgr = execution_manager
        self._sync_service = sync_service
        self._order_mgr = order_manager
        self._repo = repository

    @handle(ExecutionRequested)
    async def on_execution_requested(self, event: ExecutionRequested) -> None:
        """Handle human-in-the-loop manual trade approval execution triggers."""
        logger.info("execution_coordinator_received_requested", correlation_id=str(event.correlation_id))
        try:
            # We mock the trade_id (same as correlation_id or unique)
            await self._exec_mgr.execute_trade(
                trade_id=event.correlation_id,
                correlation_id=event.correlation_id,
                symbol=event.symbol,
                direction=event.direction,
                quantity=event.quantity,
                order_type="MARKET",  # Default market execution order type
                price=event.entry_price,
                check_market_hours=True,
            )
        except Exception as exc:
            logger.error("execution_coordinator_requested_processing_failed", correlation_id=str(event.correlation_id), error=str(exc))

    @handle(BrokerOrderUpdated)
    async def on_broker_order_updated(self, event: BrokerOrderUpdated) -> None:
        """Handle real-time status update broadcasts from the broker adapter stream."""
        logger.info("execution_coordinator_received_order_updated", correlation_id=str(event.correlation_id), broker_order_id=event.broker_order_id)
        order = await self._repo.get_order_by_broker_id(event.broker_order_id)
        if order:
            try:
                await self._sync_service.synchronize_order(order.order_id)
            except Exception as exc:
                logger.error("execution_coordinator_sync_failed", order_id=str(order.order_id), error=str(exc))

    @handle(BrokerTradeUpdated)
    async def on_broker_trade_updated(self, event: BrokerTradeUpdated) -> None:
        """Handle execution fills reported from execution stream."""
        logger.info("execution_coordinator_received_trade_updated", correlation_id=str(event.correlation_id), broker_order_id=event.broker_order_id)
        try:
            await self._order_mgr.process_fill(
                broker_order_id=event.broker_order_id,
                fill_price=event.fill_price,
                fill_quantity=event.fill_quantity,
            )
        except Exception as exc:
            logger.error("execution_coordinator_fill_processing_failed", broker_order_id=event.broker_order_id, error=str(exc))

    @handle(MarketClosed)
    async def on_market_closed(self, event: MarketClosed) -> None:
        """Aborts all active pending execution sessions and cancels broker orders on market close."""
        logger.info("execution_coordinator_received_market_closed", timestamp=str(event.timestamp))
        sessions = await self._repo.get_all_sessions(limit=500)
        # Find active sessions (status == CREATED, VALIDATED, SUBMITTED, PENDING, PARTIALLY_FILLED)
        active_statuses = (
            ExecutionStatus.CREATED,
            ExecutionStatus.VALIDATED,
            ExecutionStatus.SUBMITTED,
            ExecutionStatus.PENDING,
            ExecutionStatus.PARTIALLY_FILLED,
        )
        active_sessions = [s for s in sessions if s.status in active_statuses]

        for session in active_sessions:
            logger.info("aborting_active_execution_session_on_market_close", execution_id=str(session.execution_id))
            orders = await self._repo.get_orders_for_execution(session.execution_id)
            for order in orders:
                if order.status not in ("FILLED", "CANCELLED", "REJECTED", "FAILED"):
                    try:
                        await self._order_mgr.cancel_order(order.order_id)
                    except Exception as exc:
                        logger.error("market_close_cancel_order_failed", order_id=str(order.order_id), error=str(exc))
