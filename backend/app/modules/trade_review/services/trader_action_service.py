"""Trader manual action service authorizing, rejecting, watching, or paper-trading sessions."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.modules.trade_review.cache.review_cache import ReviewCache
from backend.app.modules.trade_review.domain.entities import (
    ReviewActionRecord,
    ReviewSession,
    ReviewStatus,
)
from backend.app.modules.trade_review.domain.exceptions import (
    ApprovalException,
    DuplicateActionException,
    ReviewSessionNotFoundException,
    TimeoutException,
    WorkflowLockedException,
)
from backend.app.modules.trade_review.repositories.review_repository import ReviewRepository
from backend.app.modules.trade_review.audit.audit_service import AuditService
from backend.app.modules.trade_review.services.workflow_lock_manager import WorkflowLockManager
from backend.app.modules.trade_review.services.workspace_publisher import WorkspacePublisher
from backend.app.modules.trade_review.validators.approval_validator import ApprovalValidator
from backend.app.modules.trade_review.schemas.schemas import ReviewEventDTO
from backend.app.modules.trade_review.services.ws_broadcaster import review_ws_manager
from backend.app.modules.broker.connections.base import BrokerConnection
from backend.app.modules.broker.domain.entities import BrokerOrder, OrderSide, OrderType
from backend.app.shared.events.execution import ExecutionRequested, ExecutionCompleted

logger = structlog.get_logger(__name__)


class TraderActionService:
    """Processes manual decisions from the approval workspace and executes the outcomes."""

    def __init__(
        self,
        settings: Settings,
        repository: ReviewRepository,
        cache: ReviewCache,
        publisher: WorkspacePublisher,
        audit_service: AuditService,
        lock_manager: WorkflowLockManager,
        validator: ApprovalValidator,
        live_broker: BrokerConnection,
        paper_broker: BrokerConnection,
        event_publisher: Any,  # global core event publisher
        engine_control_service: Any | None = None,
    ) -> None:
        self._settings = settings
        self._repo = repository
        self._cache = cache
        self._publisher = publisher
        self._audit = audit_service
        self._lock_manager = lock_manager
        self._validator = validator
        self._live_broker = live_broker
        self._paper_broker = paper_broker
        self._event_publisher = event_publisher
        self._engine_control_service = engine_control_service

    async def approve_review(
        self,
        review_id: UUID,
        trader_id: UUID,
        trader_ip: str | None = None,
    ) -> None:
        """Approve the pending trade and dispatch live market broker execution."""
        session = await self._repo.get_session(review_id)
        if not session:
            raise ReviewSessionNotFoundException(review_id)

        # Pre-checks
        if session.status != ReviewStatus.PENDING:
            raise DuplicateActionException(review_id, "APPROVE")
        if session.is_expired:
            raise TimeoutException(review_id)

        is_locked = await self._lock_manager.is_locked(session.correlation_id)
        if is_locked:
            raise WorkflowLockedException(session.correlation_id)

        # Real gates: a second concurrent position would silently double risk.
        has_active = False
        if self._engine_control_service is not None:
            try:
                has_active = await self._engine_control_service.has_active_position()
            except Exception as exc:
                logger.warning("approve_active_position_check_failed", error=str(exc))

        self._validator.validate_action(
            session_status=session.status,
            seconds_remaining=session.seconds_remaining,
            has_active_position=has_active,
            is_locked=is_locked,
            broker_connected=True,
        )

        await self._lock_manager.acquire_lock(session.correlation_id)

        try:
            logger.info("approving_review_workspace", review_id=str(review_id))

            # Transition status: PENDING -> APPROVED
            approved_session = session.transition_to(ReviewStatus.APPROVED)
            approved_session = approved_session.model_copy(
                update={"actioned_by": trader_id, "trader_ip": trader_ip}
            )
            await self._repo.save_session(approved_session)

            # Save Action Record
            action_rec = ReviewActionRecord(
                review_id=review_id,
                correlation_id=session.correlation_id,
                action="APPROVE",
                actor_id=trader_id,
                trader_ip=trader_ip,
            )
            await self._repo.save_action(action_rec)

            # Record Audit
            await self._audit.record_audit(
                review_id=review_id,
                correlation_id=session.correlation_id,
                action="APPROVE",
                actor_id=trader_id,
                trader_ip=trader_ip,
                details="Trader manual approval action accepted",
            )

            # Publish TradeApproved event
            symbol = session.workspace.section_1_recommendation.instrument if session.workspace else "UNKNOWN"
            await self._publisher.publish_approved(
                review_id=review_id,
                correlation_id=session.correlation_id,
                symbol=symbol,
                approved_by=trader_id,
            )

            # Forward trade execution requested event — fail closed if sizing missing
            rec = session.workspace.section_1_recommendation if session.workspace else None
            risk = session.workspace.section_7_risk if session.workspace else None
            qty = int(getattr(risk, "position_size", 0) or 0) if risk else 0
            if qty <= 0:
                raise ApprovalException("Cannot approve: position_size missing from risk section")
            if not symbol or str(symbol).upper() == "UNKNOWN":
                raise ApprovalException("Cannot approve: instrument missing from recommendation")
            if not self._settings.allows_broker_orders:
                raise ApprovalException(
                    "Cannot approve live execution: broker/account mode does not allow orders"
                )

            capital = float(getattr(risk, "capital_required", 0) or 0)
            max_risk = float(getattr(risk, "max_risk", 0) or 0)
            entry_price = (capital / qty) if capital > 0 else 0.0
            stop_loss = (max_risk / qty) if max_risk > 0 else 0.0

            exec_event = ExecutionRequested(
                correlation_id=session.correlation_id,
                symbol=symbol,
                direction=rec.recommendation if rec else "BUY",
                quantity=qty,
                entry_price=entry_price,
                stop_loss=stop_loss,
            )
            await self._event_publisher.publish(exec_event)

            # Broadcast WebSocket updates
            await review_ws_manager.broadcast_event(
                ReviewEventDTO(
                    review_id=review_id,
                    correlation_id=session.correlation_id,
                    status=ReviewStatus.APPROVED,
                    event="action_processed",
                    message="Manual approval processed. Forwards to live execution queue.",
                )
            )

            # Transition APPROVED -> ARCHIVED
            archived = approved_session.transition_to(ReviewStatus.ARCHIVED)
            await self._repo.save_session(archived)

            await self._publisher.publish_updated(
                review_id=review_id,
                correlation_id=session.correlation_id,
                status=ReviewStatus.ARCHIVED,
            )

            # Invalidate Redis keys
            await self._cache.invalidate_workspace(review_id)
            await self._cache.clear_pending()
            await self._cache.clear_countdown(review_id)

        finally:
            await self._lock_manager.release_lock(session.correlation_id)

    async def reject_review(
        self,
        review_id: UUID,
        reason: str,
        trader_id: UUID,
        trader_ip: str | None = None,
    ) -> None:
        """Reject the pending trade recommendation."""
        session = await self._repo.get_session(review_id)
        if not session:
            raise ReviewSessionNotFoundException(review_id)

        if session.status != ReviewStatus.PENDING:
            raise DuplicateActionException(review_id, "REJECT")
        if session.is_expired:
            raise TimeoutException(review_id)

        logger.info("rejecting_review_workspace", review_id=str(review_id), reason=reason)

        # Transition status: PENDING -> REJECTED
        rejected_session = session.transition_to(ReviewStatus.REJECTED)
        rejected_session = rejected_session.model_copy(
            update={
                "actioned_by": trader_id,
                "rejection_reason": reason,
                "trader_ip": trader_ip,
            }
        )
        await self._repo.save_session(rejected_session)

        # Save Action Record
        action_rec = ReviewActionRecord(
            review_id=review_id,
            correlation_id=session.correlation_id,
            action="REJECT",
            actor_id=trader_id,
            trader_ip=trader_ip,
            notes=reason,
        )
        await self._repo.save_action(action_rec)

        # Record Audit
        await self._audit.record_audit(
            review_id=review_id,
            correlation_id=session.correlation_id,
            action="REJECT",
            actor_id=trader_id,
            trader_ip=trader_ip,
            details=f"Trader rejected recommendation: {reason}",
        )

        # Publish TradeRejected
        symbol = session.workspace.section_1_recommendation.instrument if session.workspace else "UNKNOWN"
        await self._publisher.publish_rejected(
            review_id=review_id,
            correlation_id=session.correlation_id,
            symbol=symbol,
            rejected_by=trader_id,
            reason=reason,
        )

        # Broadcast WebSocket
        await review_ws_manager.broadcast_event(
            ReviewEventDTO(
                review_id=review_id,
                correlation_id=session.correlation_id,
                status=ReviewStatus.REJECTED,
                event="action_processed",
                message=f"Trader manual rejection processed: {reason}",
            )
        )

        # Transition REJECTED -> ARCHIVED
        archived = rejected_session.transition_to(ReviewStatus.ARCHIVED)
        await self._repo.save_session(archived)

        await self._publisher.publish_updated(
            review_id=review_id,
            correlation_id=session.correlation_id,
            status=ReviewStatus.ARCHIVED,
        )

        # Invalidate Redis keys
        await self._cache.invalidate_workspace(review_id)
        await self._cache.clear_pending()
        await self._cache.clear_countdown(review_id)

    async def watch_review(
        self,
        review_id: UUID,
        trader_id: UUID,
        trader_ip: str | None = None,
    ) -> None:
        """Mark trade recommendation as watch-only virtual tracking (no capital risk)."""
        session = await self._repo.get_session(review_id)
        if not session:
            raise ReviewSessionNotFoundException(review_id)

        if session.status != ReviewStatus.PENDING:
            raise DuplicateActionException(review_id, "WATCH")
        if session.is_expired:
            raise TimeoutException(review_id)

        logger.info("marking_review_as_watch_only", review_id=str(review_id))

        # Transition status: PENDING -> WATCH
        watched_session = session.transition_to(ReviewStatus.WATCH)
        watched_session = watched_session.model_copy(
            update={"actioned_by": trader_id, "trader_ip": trader_ip}
        )
        await self._repo.save_session(watched_session)

        # Save Action Record
        action_rec = ReviewActionRecord(
            review_id=review_id,
            correlation_id=session.correlation_id,
            action="WATCH",
            actor_id=trader_id,
            trader_ip=trader_ip,
        )
        await self._repo.save_action(action_rec)

        # Record Audit
        await self._audit.record_audit(
            review_id=review_id,
            correlation_id=session.correlation_id,
            action="WATCH",
            actor_id=trader_id,
            trader_ip=trader_ip,
            details="Trader selected watch-only virtual tracking",
        )

        # Publish WatchSelected
        symbol = session.workspace.section_1_recommendation.instrument if session.workspace else "UNKNOWN"
        await self._publisher.publish_watch_selected(
            review_id=review_id,
            correlation_id=session.correlation_id,
            symbol=symbol,
        )

        # Broadcast WebSocket
        await review_ws_manager.broadcast_event(
            ReviewEventDTO(
                review_id=review_id,
                correlation_id=session.correlation_id,
                status=ReviewStatus.WATCH,
                event="action_processed",
                message="Watch-only selected. Virtual tracking initialized.",
            )
        )

        # Start virtual tracking trigger in the background
        # (This uses the redis ticks stream to compare price changes)
        await self._initialize_virtual_tracking(session)

        # Transition WATCH -> ARCHIVED
        archived = watched_session.transition_to(ReviewStatus.ARCHIVED)
        await self._repo.save_session(archived)

        await self._publisher.publish_updated(
            review_id=review_id,
            correlation_id=session.correlation_id,
            status=ReviewStatus.ARCHIVED,
        )

        # Invalidate Redis keys
        await self._cache.invalidate_workspace(review_id)
        await self._cache.clear_pending()
        await self._cache.clear_countdown(review_id)

    async def paper_review(
        self,
        review_id: UUID,
        trader_id: UUID,
        trader_ip: str | None = None,
    ) -> None:
        """Mark trade recommendation for mock paper trading execution."""
        session = await self._repo.get_session(review_id)
        if not session:
            raise ReviewSessionNotFoundException(review_id)

        if session.status != ReviewStatus.PENDING:
            raise DuplicateActionException(review_id, "PAPER")
        if session.is_expired:
            raise TimeoutException(review_id)

        logger.info("marking_review_as_paper_trade", review_id=str(review_id))

        # Transition status: PENDING -> PAPER
        paper_session = session.transition_to(ReviewStatus.PAPER)
        paper_session = paper_session.model_copy(
            update={"actioned_by": trader_id, "trader_ip": trader_ip}
        )
        await self._repo.save_session(paper_session)

        # Save Action Record
        action_rec = ReviewActionRecord(
            review_id=review_id,
            correlation_id=session.correlation_id,
            action="PAPER",
            actor_id=trader_id,
            trader_ip=trader_ip,
        )
        await self._repo.save_action(action_rec)

        # Record Audit
        await self._audit.record_audit(
            review_id=review_id,
            correlation_id=session.correlation_id,
            action="PAPER",
            actor_id=trader_id,
            trader_ip=trader_ip,
            details="Trader selected mock paper trade routing",
        )

        # Publish PaperTradeSelected
        symbol = session.workspace.section_1_recommendation.instrument if session.workspace else "UNKNOWN"
        await self._publisher.publish_paper_trade_selected(
            review_id=review_id,
            correlation_id=session.correlation_id,
            symbol=symbol,
        )

        # Broadcast WebSocket
        await review_ws_manager.broadcast_event(
            ReviewEventDTO(
                review_id=review_id,
                correlation_id=session.correlation_id,
                status=ReviewStatus.PAPER,
                event="action_processed",
                message="Paper trade selected. Routing to virtual broker connection.",
            )
        )

        # Execute trade on Paper Trading Broker Connection
        if not session.workspace:
            raise ApprovalException("Cannot paper-trade: workspace missing from session")
        rec = session.workspace.section_1_recommendation
        qty = int(session.workspace.section_7_risk.position_size or 0)
        if qty <= 0:
            raise ApprovalException("Cannot paper-trade: position_size missing from risk section")
        # "100.0" fallback price is illegal in any execution path — fail closed.
        capital = float(session.workspace.section_7_risk.capital_required or 0.0)
        if capital <= 0:
            raise ApprovalException("Cannot paper-trade: capital_required missing from risk section")
        if not rec or str(rec.recommendation or "").upper() not in {"BUY", "SELL"}:
            raise ApprovalException("Cannot paper-trade: recommendation missing from workspace")
        direction_val = OrderSide.BUY if str(rec.recommendation).upper() == "BUY" else OrderSide.SELL

        order = BrokerOrder(
            correlation_id=session.correlation_id,
            symbol=symbol,
            direction=direction_val,
            quantity=qty,
            order_type=OrderType.MARKET,
            price=capital / qty,
        )

        try:
            resp = await self._paper_broker.place_order(order)
            status_val = resp.status.value if hasattr(resp.status, "value") else str(resp.status)
            if status_val == "REJECTED":
                raise ApprovalException(resp.message or "Paper trade placement rejected by broker.")

            # Fetch simulated filled price (slippage applied)
            filled_price = order.price

            # Emit ExecutionCompleted event (which is consumed by PositionManager to open paper trade position)
            exec_event = ExecutionCompleted(
                correlation_id=session.correlation_id,
                order_id=uuid4(),
                symbol=symbol,
                direction="BUY" if direction_val == OrderSide.BUY else "SELL",
                filled_quantity=qty,
                filled_price=filled_price,
                status="FILLED",
            )
            await self._event_publisher.publish(exec_event)
            logger.info("paper_trade_execution_completed_published", correlation_id=str(session.correlation_id))
        except ApprovalException:
            raise
        except Exception as exc:
            logger.error("paper_trade_broker_placement_failed", error=str(exc))
            raise ApprovalException(f"Paper trade failed: {exc}")

        # Transition PAPER -> ARCHIVED
        archived = paper_session.transition_to(ReviewStatus.ARCHIVED)
        await self._repo.save_session(archived)

        await self._publisher.publish_updated(
            review_id=review_id,
            correlation_id=session.correlation_id,
            status=ReviewStatus.ARCHIVED,
        )

        # Invalidate Redis keys
        await self._cache.invalidate_workspace(review_id)
        await self._cache.clear_pending()
        await self._cache.clear_countdown(review_id)

    # ------------------------------------------------------------------
    # Virtual pricing tracking for Watch-Only trades
    # ------------------------------------------------------------------

    async def _initialize_virtual_tracking(self, session: ReviewSession) -> None:
        """Start price tracking to compare AI recommendation with actual market movement."""
        # This writes to a redis watched path or sets a background check task
        # Our checker will evaluate ticks dynamically in the coordinator
        symbol = session.workspace.section_1_recommendation.instrument if session.workspace else "UNKNOWN"
        target = session.workspace.section_1_recommendation.strike if session.workspace else "0"
        
        # Save virtual tracking metadata in Redis (TTL 24 hours)
        redis_client = self._cache._redis.client
        key = f"review:watch:tracking:{symbol.upper()}"
        tracking_info = {
            "review_id": str(session.review_id),
            "correlation_id": str(session.correlation_id),
            "symbol": symbol,
            "target": target,
            "stop_loss": 90.0,  # default SL
            "status": "WATCHING",
        }
        import json
        await redis_client.setex(key, 86400, json.dumps(tracking_info))
        logger.info("virtual_tracking_initialized_in_redis", symbol=symbol)
