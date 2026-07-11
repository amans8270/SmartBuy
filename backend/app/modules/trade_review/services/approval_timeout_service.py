"""Background daemon detecting and processing workspace session timeouts."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import UUID

import structlog

from backend.app.modules.trade_review.cache.review_cache import ReviewCache
from backend.app.modules.trade_review.domain.entities import ReviewStatus
from backend.app.modules.trade_review.repositories.review_repository import ReviewRepository
from backend.app.modules.trade_review.audit.audit_service import AuditService
from backend.app.modules.trade_review.services.workspace_publisher import WorkspacePublisher
from backend.app.modules.trade_review.services.ws_broadcaster import review_ws_manager
from backend.app.modules.trade_review.schemas.schemas import ReviewEventDTO

logger = structlog.get_logger(__name__)


class ApprovalTimeoutService:
    """Monitors active pending workspaces, transitioning them to EXPIRED when times out."""

    def __init__(
        self,
        repository: ReviewRepository,
        cache: ReviewCache,
        publisher: WorkspacePublisher,
        audit_service: AuditService,
        check_interval_seconds: float = 1.0,
    ) -> None:
        self._repo = repository
        self._cache = cache
        self._publisher = publisher
        self._audit = audit_service
        self._interval = check_interval_seconds
        self._running = False
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        """Start the background check loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info("review_timeout_service_started")

    async def stop(self) -> None:
        """Stop the background check loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("review_timeout_service_stopped")

    async def _loop(self) -> None:
        """Periodic checkout execution."""
        while self._running:
            try:
                await self._check_timeouts()
            except Exception as exc:
                logger.error("review_timeout_check_loop_failed", error=str(exc))
            await asyncio.sleep(self._interval)

    async def _check_timeouts(self) -> None:
        """Query active pending session, checking countdown ticks."""
        pending_id = await self._cache.get_pending_id()
        if not pending_id:
            # Fallback check DB just in case Redis crashed
            pending = await self._repo.get_pending_session()
            if not pending:
                return
            pending_id = pending.review_id

        session = await self._repo.get_session(pending_id)
        if not session or session.status != ReviewStatus.PENDING:
            return

        # Broadcast live tick to WebSockets
        sec_rem = session.seconds_remaining
        await review_ws_manager.broadcast_countdown(
            review_id=session.review_id,
            correlation_id=session.correlation_id,
            seconds_remaining=sec_rem,
            status=session.status,
        )

        if session.is_expired:
            logger.info("review_session_timeout_detected", review_id=str(session.review_id))
            await self._process_timeout(session.review_id)

    async def _process_timeout(self, review_id: UUID) -> None:
        """Transition session to EXPIRED / ARCHIVED."""
        session = await self._repo.get_session(review_id)
        if not session or session.status != ReviewStatus.PENDING:
            return

        # PENDING -> EXPIRED
        expired_session = session.transition_to(ReviewStatus.EXPIRED)
        await self._repo.save_session(expired_session)

        # Audit Log
        await self._audit.record_audit(
            review_id=review_id,
            correlation_id=session.correlation_id,
            action="EXPIRED",
            details="Workspace session expired without user action",
        )

        # Publish ReviewExpired event
        symbol = session.workspace.section_1_recommendation.instrument if session.workspace else "UNKNOWN"
        await self._publisher.publish_expired(
            review_id=review_id,
            correlation_id=session.correlation_id,
            symbol=symbol,
        )

        # Broadcast WS Closed
        await review_ws_manager.broadcast_event(
            ReviewEventDTO(
                review_id=review_id,
                correlation_id=session.correlation_id,
                status=ReviewStatus.EXPIRED,
                event="review_closed",
                message="Review session has expired.",
            )
        )

        # EXPIRED -> ARCHIVED
        archived = expired_session.transition_to(ReviewStatus.ARCHIVED)
        await self._repo.save_session(archived)

        await self._publisher.publish_updated(
            review_id=review_id,
            correlation_id=session.correlation_id,
            status=ReviewStatus.ARCHIVED,
        )

        # Invalidate cache pointers
        await self._cache.invalidate_workspace(review_id)
        await self._cache.clear_pending()
        await self._cache.clear_countdown(review_id)
