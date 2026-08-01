"""Broker synchronization service to align local states with the broker."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional
from uuid import UUID

import structlog

from backend.app.modules.broker.connections.base import BrokerConnection
from backend.app.modules.broker.domain.entities import OrderStatus as BrokerOrderStatus
from backend.app.modules.execution.cache.execution_cache import ExecutionCache
from backend.app.modules.execution.domain.entities import (
    ExecutionHistoryItem,
    ExecutionSession,
    ExecutionStatus,
    Order,
)
from backend.app.modules.execution.domain.exceptions import SynchronizationException
from backend.app.modules.execution.order_manager.manager import OrderManager
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.services.execution_publisher import ExecutionPublisher
from backend.app.modules.execution.services.order_state_machine import OrderStateMachine
from backend.app.modules.execution.services.workflow_lock_manager import WorkflowLockManager

logger = structlog.get_logger(__name__)


class BrokerSynchronizationService:
    """Synchronizes local order records, fill counts, and session statuses with the broker's source of truth."""

    def __init__(
        self,
        repository: ExecutionRepository,
        cache: ExecutionCache,
        broker_connection: BrokerConnection,
        order_manager: OrderManager,
        lock_manager: WorkflowLockManager,
        publisher: ExecutionPublisher,
    ) -> None:
        self._repo = repository
        self._cache = cache
        self._broker = broker_connection
        self._order_manager = order_manager
        self._lock_manager = lock_manager
        self._publisher = publisher
        self.sync_failures_count = 0

    async def synchronize_order(self, order_id: UUID) -> Order:
        """Polls broker order status and updates local database structures, fills, and session workflow states."""
        order = await self._repo.get_order(order_id)
        if not order:
            self.sync_failures_count += 1
            raise SynchronizationException(order_id, "Order not found in database.")

        if not order.broker_order_id:
            logger.debug("order_missing_broker_id_sync_skipped", order_id=str(order_id))
            return order

        try:
            broker_status = await self._broker.get_order_status(order.broker_order_id)
            status_str = broker_status.value if hasattr(broker_status, "value") else str(broker_status)

            if order.status != status_str:
                logger.info(
                    "sync_updating_order_status",
                    order_id=str(order_id),
                    old_status=order.status,
                    new_status=status_str,
                )

                # Process state transitions
                session = await self._repo.get_session_by_correlation(order.correlation_id)
                if not session:
                    # Try by correlation ID or fallback to loading any active session
                    sessions = await self._repo.get_all_sessions(limit=10)
                    session = sessions[0] if sessions else None

                if not session:
                    raise SynchronizationException(order_id, f"Execution session for correlation {order.correlation_id} not found.")

                if status_str == "FILLED":
                    # Fully filled update
                    remaining = order.quantity - order.filled_quantity
                    if remaining > 0:
                        order = await self._order_manager.process_fill(
                            broker_order_id=order.broker_order_id,
                            fill_price=order.price,
                            fill_quantity=remaining,
                        )

                    # Update session status
                    await self._update_session_status(session, ExecutionStatus.FILLED)
                    await self._lock_manager.release_lock(session.correlation_id)
                    await self._publisher.publish_filled(session.execution_id, session.correlation_id, order.filled_price or order.price, order.quantity)
                    await self._publisher.publish_completed(session.execution_id, session.correlation_id)

                elif status_str == "PARTIALLY_FILLED":
                    # Assume a mock partial fill of half remaining for simulation
                    half_remaining = max(1, (order.quantity - order.filled_quantity) // 2)
                    order = await self._order_manager.process_fill(
                        broker_order_id=order.broker_order_id,
                        fill_price=order.price,
                        fill_quantity=half_remaining,
                    )
                    await self._update_session_status(session, ExecutionStatus.PARTIALLY_FILLED)
                    await self._publisher.publish_partially_filled(
                        session.execution_id, session.correlation_id, order.filled_price or order.price, order.filled_quantity
                    )

                elif status_str in ("CANCELLED", "REJECTED"):
                    new_status = ExecutionStatus.CANCELLED if status_str == "CANCELLED" else ExecutionStatus.REJECTED
                    order = order.model_copy(update={"status": status_str})
                    await self._repo.save_order(order)

                    await self._update_session_status(session, new_status)
                    await self._lock_manager.release_lock(session.correlation_id)
                    if new_status == ExecutionStatus.REJECTED:
                        await self._publisher.publish_rejected(session.execution_id, session.correlation_id, "Rejected")

                else:
                    # Just update local order status (e.g. PENDING)
                    order = order.model_copy(update={"status": status_str})
                    await self._repo.save_order(order)

                await self._cache.cache_latest_status(order.order_id, order.status)

            return order
        except Exception as exc:
            self.sync_failures_count += 1
            logger.error("synchronization_failed", order_id=str(order_id), error=str(exc))
            raise SynchronizationException(order_id, str(exc))

    async def _update_session_status(self, session: ExecutionSession, new_status: ExecutionStatus) -> None:
        """Helper to transition session status safely."""
        old_status = session.status
        try:
            OrderStateMachine.validate_transition(old_status, new_status)
            updated = session.transition_to(new_status)
            await self._repo.save_session(updated)
            await self._cache.cache_session(updated)

            # Record history
            await self._repo.save_history(
                ExecutionHistoryItem(
                    execution_id=session.execution_id,
                    correlation_id=session.correlation_id,
                    old_status=old_status.value,
                    new_status=new_status.value,
                )
            )
        except Exception as exc:
            logger.error("sync_session_transition_failed", execution_id=str(session.execution_id), error=str(exc))
