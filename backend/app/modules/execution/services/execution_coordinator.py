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
from backend.app.shared.events.position import ExitTriggered, ExitRecommended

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
            direction = str(event.direction or "BUY").upper()
            # Normalize option-style directions to broker side
            if direction.startswith("BUY"):
                side = "BUY"
            elif direction.startswith("SELL"):
                side = "SELL"
            else:
                side = direction
            qty = int(event.quantity or 0)
            if qty <= 0:
                raise ValueError("ExecutionRequested missing positive quantity")
            if not event.symbol:
                raise ValueError("ExecutionRequested missing symbol")
            await self._exec_mgr.execute_trade(
                trade_id=event.correlation_id,
                correlation_id=event.correlation_id,
                symbol=event.symbol,
                direction=side,
                quantity=qty,
                order_type="MARKET",
                price=event.entry_price if event.entry_price and event.entry_price > 0 else None,
                check_market_hours=True,
            )
        except Exception as exc:
            logger.error(
                "execution_coordinator_requested_processing_failed",
                correlation_id=str(event.correlation_id),
                error=str(exc),
            )

    @handle(ExitTriggered)
    async def on_exit_triggered(self, event: ExitTriggered) -> None:
        """Place market exit order when position manager signals exit (SL/target/15:20)."""
        await self._execute_exit(
            correlation_id=event.correlation_id,
            symbol=event.symbol,
            exit_price=getattr(event, "exit_price", None),
            reason=getattr(event, "reason", None) or getattr(event, "trigger_type", "EXIT"),
        )

    @handle(ExitRecommended)
    async def on_exit_recommended(self, event: ExitRecommended) -> None:
        """Also honor ExitRecommended from PME publisher path."""
        await self._execute_exit(
            correlation_id=event.correlation_id,
            symbol=getattr(event, "symbol", None) or "",
            exit_price=None,
            reason=getattr(event, "reason", None) or getattr(event, "exit_trigger", "EXIT"),
        )

    async def _execute_exit(
        self,
        *,
        correlation_id: UUID,
        symbol: str,
        exit_price: float | None,
        reason: str,
    ) -> None:
        logger.info(
            "execution_coordinator_exit",
            correlation_id=str(correlation_id),
            symbol=symbol,
            reason=reason,
        )
        try:
            qty = 0
            resolved_symbol = symbol
            sessions = await self._repo.get_all_sessions(limit=100)
            for session in sessions:
                if session.correlation_id == correlation_id:
                    if session.quantity:
                        qty = int(session.quantity)
                    if not resolved_symbol and getattr(session, "symbol", None):
                        resolved_symbol = session.symbol
                    if qty and resolved_symbol:
                        break
            if not resolved_symbol:
                logger.warning("exit_missing_symbol", correlation_id=str(correlation_id), reason=reason)
                return
            if qty <= 0:
                logger.error(
                    "exit_missing_quantity",
                    correlation_id=str(correlation_id),
                    reason=reason,
                )
                return

            await self._exec_mgr.execute_trade(
                trade_id=correlation_id,
                correlation_id=correlation_id,
                symbol=resolved_symbol,
                direction="SELL",
                quantity=qty,
                order_type="MARKET",
                price=float(exit_price) if exit_price else None,
                check_market_hours=False,  # force square-off even near close
                has_active_position=True,
            )
        except Exception as exc:
            logger.error(
                "execution_coordinator_exit_failed",
                correlation_id=str(correlation_id),
                error=str(exc),
            )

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
