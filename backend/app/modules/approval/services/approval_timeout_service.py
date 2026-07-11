"""Approval Timeout Service — monitors and processes expired pending sessions."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import UUID

import structlog

from backend.app.modules.approval.cache.approval_cache import ApprovalCache
from backend.app.modules.approval.domain.entities import ApprovalStatus
from backend.app.modules.approval.repositories.approval_repository import ApprovalRepository
from backend.app.modules.approval.services.approval_audit_service import ApprovalAuditService
from backend.app.modules.approval.services.approval_publisher import ApprovalPublisher
from backend.app.modules.approval.services.ws_broadcaster import approval_ws_manager
from backend.app.modules.approval.schemas.schemas import ApprovalEventDTO

logger = structlog.get_logger(__name__)


class ApprovalTimeoutService:
    """Monitors active pending sessions and processes timeouts when they expire."""

    def __init__(
        self,
        repository: ApprovalRepository,
        cache: ApprovalCache,
        publisher: ApprovalPublisher,
        audit_service: ApprovalAuditService,
    ) -> None:
        self._repo = repository
        self._cache = cache
        self._publisher = publisher
        self._audit = audit_service
        self._monitoring_task: asyncio.Task | None = None

    def start(self) -> None:
        """Start the background timeout checker loop."""
        if self._monitoring_task is None or self._monitoring_task.done():
            self._monitoring_task = asyncio.create_task(self._run_loop())
            logger.info("approval_timeout_service_started")

    async def stop(self) -> None:
        """Stop the background timeout checker loop."""
        if self._monitoring_task and not self._monitoring_task.done():
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
            logger.info("approval_timeout_service_stopped")

    async def check_timeouts(self) -> None:
        """Scan cache / database for expired pending sessions and process them."""
        # 1. Check Redis pending pointer
        pending_id = await self._cache.get_pending_id()
        if not pending_id:
            # Fallback to database query for pending status
            session = await self._repo.get_pending_session()
            if not session:
                return
            pending_id = session.approval_id

        session = await self._repo.get_session(pending_id)
        if not session or session.status != ApprovalStatus.PENDING:
            return

        # 2. Check if expired
        if session.is_expired:
            await self.expire_session(session.approval_id)

    async def expire_session(self, approval_id: UUID) -> None:
        """Process the expiry of a pending session."""
        session = await self._repo.get_session(approval_id)
        if not session or session.status != ApprovalStatus.PENDING:
            return

        logger.warn(
            "approval_session_expired",
            approval_id=str(approval_id),
            correlation_id=str(session.correlation_id),
        )

        # Transition status: PENDING -> EXPIRED
        expired_session = session.transition_to(ApprovalStatus.EXPIRED)
        await self._repo.save_session(expired_session)

        # Record audit
        await self._audit.record_action(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
            action=ApprovalStatus.EXPIRED,
            reason="Session validity timeout elapsed",
            decision_id=session.decision_id,
            risk_id=session.risk_id,
        )

        # Publish TradeExpired
        symbol = session.trade_card.instrument if session.trade_card else "UNKNOWN"
        await self._publisher.publish_expired(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
            symbol=symbol,
        )

        # WebSocket broadcast
        await approval_ws_manager.broadcast_event(
            ApprovalEventDTO(
                approval_id=approval_id,
                correlation_id=session.correlation_id,
                status=ApprovalStatus.EXPIRED,
                event="expired",
                message="Approval session expired",
            )
        )

        # Archive session: EXPIRED -> ARCHIVED
        archived_session = expired_session.transition_to(ApprovalStatus.ARCHIVED)
        await self._repo.save_session(archived_session)

        # Record audit
        await self._audit.record_action(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
            action=ApprovalStatus.ARCHIVED,
            reason="Automatic archive after expiry",
            decision_id=session.decision_id,
            risk_id=session.risk_id,
        )

        # Invalidate cache pointers & release lock
        await self._cache.invalidate_session(approval_id)
        await self._cache.clear_pending()
        await self._cache.clear_countdown(approval_id)
        await self._cache.release_lock(session.correlation_id)

        # Publish ApprovalArchived
        await self._publisher.publish_archived(
            approval_id=approval_id,
            correlation_id=session.correlation_id,
        )

    # ------------------------------------------------------------------
    # Private loop
    # ------------------------------------------------------------------

    async def _run_loop(self) -> None:
        """Periodically check for timeouts every 1 second."""
        while True:
            try:
                await self.check_timeouts()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("approval_timeout_loop_error", error=str(exc))
            await asyncio.sleep(1.0)
