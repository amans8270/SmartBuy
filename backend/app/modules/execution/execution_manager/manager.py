"""Execution manager orchestrating the trade execution lifecycle and retry logic."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Optional
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.modules.execution.cache.execution_cache import ExecutionCache
from backend.app.modules.execution.domain.entities import (
    ExecutionHistoryItem,
    ExecutionSession,
    ExecutionStatus,
)
from backend.app.modules.execution.domain.exceptions import (
    DuplicateExecutionException,
    ExecutionException,
)
from backend.app.modules.execution.order_manager.manager import OrderManager
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.services.execution_publisher import ExecutionPublisher
from backend.app.modules.execution.services.execution_queue import ExecutionQueue
from backend.app.modules.execution.services.order_audit_service import OrderAuditService
from backend.app.modules.execution.services.order_state_machine import OrderStateMachine
from backend.app.modules.execution.services.workflow_lock_manager import WorkflowLockManager
from backend.app.modules.execution.services.ws_broadcaster import execution_ws_manager
from backend.app.modules.execution.validators.order_validator import OrderValidator

logger = structlog.get_logger(__name__)


class ExecutionManager:
    """Orchestrates trade executions, locks workflows, validates parameters, and executes retry policies."""

    def __init__(
        self,
        settings: Settings,
        repository: ExecutionRepository,
        cache: ExecutionCache,
        lock_manager: WorkflowLockManager,
        validator: OrderValidator,
        order_manager: OrderManager,
        publisher: ExecutionPublisher,
        audit: OrderAuditService,
        queue: ExecutionQueue,
    ) -> None:
        self._settings = settings
        self._repo = repository
        self._cache = cache
        self._lock_manager = lock_manager
        self._validator = validator
        self._order_manager = order_manager
        self._publisher = publisher
        self._audit = audit
        self._queue = queue

    async def execute_trade(
        self,
        *,
        trade_id: UUID,
        correlation_id: UUID,
        symbol: str,
        direction: str,
        quantity: int,
        order_type: str,
        price: Optional[float] = None,
        trigger_price: Optional[float] = None,
        available_funds: float | None = None,
        has_active_position: bool = False,
        broker_connected: bool = True,
        check_market_hours: bool = True,
    ) -> ExecutionSession:
        """Entrypoint for trade execution. Orchestrates validation, locking, order submission, and retries."""
        if not symbol or str(symbol).upper() == "UNKNOWN":
            raise ExecutionException("Execution rejected: symbol is required")
        if quantity is None or int(quantity) <= 0:
            raise ExecutionException("Execution rejected: quantity must be a positive integer")
        if not self._settings.allows_broker_orders:
            raise ExecutionException(
                "Execution rejected: trading disabled for current broker/account mode "
                f"({self._settings.broker_mode}/{self._settings.constitution_account_mode})"
            )
        # Never invent live funds — use configured paper balance only for non-live modes
        if available_funds is None:
            if self._settings.is_live_trading:
                raise ExecutionException(
                    "Execution rejected: available_funds required for LIVE trading"
                )
            available_funds = float(self._settings.account_balance)

        execution_id = uuid4()
        idempotency_key = f"exec:{correlation_id}"

        # 1. Register session in active queue
        if not self._queue.register(execution_id):
            raise ExecutionException("Execution session is already in-flight.")

        try:
            # 2. Acquire Workflow Locks
            await self._lock_manager.acquire_lock(correlation_id, execution_id)
        except DuplicateExecutionException:
            self._queue.deregister(execution_id)
            raise

        # 3. Create Execution Session
        session = ExecutionSession(
            execution_id=execution_id,
            trade_id=trade_id,
            correlation_id=correlation_id,
            status=ExecutionStatus.CREATED,
            symbol=symbol,
            direction=direction,
            quantity=quantity,
            order_type=order_type,
            price=price,
            trigger_price=trigger_price,
            idempotency_key=idempotency_key,
        )
        await self._repo.save_session(session)
        await self._cache.cache_session(session)
        await self._transition_state(session, ExecutionStatus.CREATED, ExecutionStatus.CREATED)
        await self._publisher.publish_started(execution_id, correlation_id)
        await execution_ws_manager.broadcast_event(execution_id, correlation_id, "ExecutionStarted", "CREATED", "Trade execution session started.")

        try:
            # 4. Perform Order Validations
            self._validator.validate_order(
                symbol=symbol,
                quantity=quantity,
                price=price,
                trigger_price=trigger_price,
                available_funds=available_funds,
                has_active_position=has_active_position,
                broker_connected=broker_connected,
                check_market_hours=check_market_hours,
            )
            session = await self._update_session_status(session, ExecutionStatus.VALIDATED)

            # Audit request payload
            await self._audit.record_audit(
                execution_id=execution_id,
                correlation_id=correlation_id,
                action="VALIDATE",
                payload={"symbol": symbol, "quantity": quantity, "price": price},
            )

        except Exception as exc:
            # Transition to FAILED and release lock
            session = await self._update_session_status(session, ExecutionStatus.FAILED)
            await self._lock_manager.release_lock(correlation_id)
            self._queue.deregister(execution_id)
            await self._publisher.publish_failed(execution_id, correlation_id, f"Validation failed: {str(exc)}")
            raise ExecutionException(f"Order validation failed: {str(exc)}")

        # 5. Submit to broker with Retry Policy
        retry_count = 0
        max_retries = 3
        base_backoff = 0.5  # seconds
        last_error: Optional[str] = None

        while retry_count <= max_retries:
            try:
                session = await self._update_session_status(session, ExecutionStatus.SUBMITTED)
                await self._publisher.publish_submitted(execution_id, correlation_id)

                order = await self._order_manager.submit_order(
                    execution_id=execution_id,
                    correlation_id=correlation_id,
                    symbol=symbol,
                    direction=direction,
                    quantity=quantity,
                    order_type=order_type,
                    price=price,
                    trigger_price=trigger_price,
                )

                # Transition session state based on order placement status
                final_status = ExecutionStatus.PENDING
                if order.status == "FILLED":
                    final_status = ExecutionStatus.FILLED
                elif order.status == "REJECTED":
                    final_status = ExecutionStatus.REJECTED

                session = await self._update_session_status(session, final_status)

                # Record response audit
                await self._audit.record_audit(
                    execution_id=execution_id,
                    correlation_id=correlation_id,
                    action="SUBMIT_RESPONSE",
                    payload={"broker_order_id": order.broker_order_id, "status": order.status},
                )

                if final_status == ExecutionStatus.FILLED:
                    await self._publisher.publish_filled(execution_id, correlation_id, order.filled_price or order.price, order.quantity)
                    await self._publisher.publish_completed(execution_id, correlation_id)
                elif final_status == ExecutionStatus.REJECTED:
                    await self._publisher.publish_rejected(execution_id, correlation_id, "Rejected by broker")
                else:
                    await self._publisher.publish_accepted(execution_id, correlation_id)

                # Deregister and return
                self._queue.deregister(execution_id)
                return session

            except Exception as exc:
                last_error = str(exc)
                # Check if failure is transient
                is_transient = self._is_transient_failure(exc)
                if not is_transient or retry_count == max_retries:
                    break

                retry_count += 1
                session = session.model_copy(update={"retry_count": retry_count, "updated_at": datetime.now(UTC)})
                await self._repo.save_session(session)
                await self._cache.cache_session(session)

                backoff = base_backoff * (2 ** (retry_count - 1))
                logger.warning(
                    "execution_transient_error_retry",
                    execution_id=str(execution_id),
                    retry_count=retry_count,
                    backoff_seconds=backoff,
                    error=last_error,
                )
                await asyncio.sleep(backoff)

        # If we reach here, order placement failed permanently
        session = await self._update_session_status(session, ExecutionStatus.FAILED)
        await self._lock_manager.release_lock(correlation_id)
        self._queue.deregister(execution_id)
        await self._publisher.publish_failed(execution_id, correlation_id, f"Execution failed: {last_error}")
        raise ExecutionException(f"Execution permanently failed: {last_error}")

    async def _update_session_status(self, session: ExecutionSession, new_status: ExecutionStatus) -> ExecutionSession:
        """Safely transition and persist session status."""
        old_status = session.status
        OrderStateMachine.validate_transition(old_status, new_status)

        updated = session.transition_to(new_status)
        await self._repo.save_session(updated)
        await self._cache.cache_session(updated)

        await self._transition_state(session, old_status, new_status)
        await execution_ws_manager.broadcast_event(
            session.execution_id,
            session.correlation_id,
            "OrderStatusUpdated",
            new_status.value,
            f"Execution session status updated from {old_status.value} to {new_status.value}."
        )
        return updated

    async def _transition_state(self, session: ExecutionSession, old_status: ExecutionStatus, new_status: ExecutionStatus) -> None:
        """Record state machine transition to history."""
        history = ExecutionHistoryItem(
            execution_id=session.execution_id,
            correlation_id=session.correlation_id,
            old_status=old_status.value,
            new_status=new_status.value,
        )
        await self._repo.save_history(history)
        logger.info(
            "execution_status_transitioned",
            execution_id=str(session.execution_id),
            old_status=old_status.value,
            new_status=new_status.value,
        )

    def _is_transient_failure(self, exc: Exception) -> bool:
        """Check if an exception is transient (network timeout, temporary broker unavailable, HTTP 5xx)."""
        msg = str(exc).lower()
        transient_indicators = [
            "timeout",
            "time out",
            "unavailable",
            "500",
            "502",
            "503",
            "504",
            "connection error",
            "network",
            "http status: 5",
        ]
        # Never retry invalid params/insufficient funds/rejections
        non_transient_indicators = [
            "funds",
            "insufficient",
            "margin",
            "invalid",
            "rejected",
            "bad request",
            "400",
            "401",
            "403",
        ]

        if any(nt in msg for nt in non_transient_indicators):
            return False

        return any(t in msg for t in transient_indicators)
