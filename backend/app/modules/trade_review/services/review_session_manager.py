"""Session manager coordinating creation, state progression, and persistence of review workspaces."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.modules.trade_review.cache.review_cache import ReviewCache
from backend.app.modules.trade_review.domain.entities import ReviewSession, ReviewStatus
from backend.app.modules.trade_review.domain.exceptions import ReviewSessionNotFoundException
from backend.app.modules.trade_review.repositories.review_repository import ReviewRepository
from backend.app.modules.trade_review.audit.audit_service import AuditService
from backend.app.modules.trade_review.services.workspace_publisher import WorkspacePublisher
from backend.app.modules.trade_review.workspace.workspace_builder import WorkspaceBuilder
from backend.app.modules.trade_review.services.ws_broadcaster import review_ws_manager
from backend.app.modules.trade_review.schemas.schemas import ReviewEventDTO, ReviewWorkspaceDTO
from backend.app.modules.position.services.position_manager import PositionManager

logger = structlog.get_logger(__name__)


class ReviewSessionManager:
    """Orchestrates manual approval center workspaces and lifecycle states."""

    def __init__(
        self,
        settings: Settings,
        repository: ReviewRepository,
        cache: ReviewCache,
        publisher: WorkspacePublisher,
        audit_service: AuditService,
        workspace_builder: WorkspaceBuilder,
        position_manager: PositionManager,
    ) -> None:
        self._settings = settings
        self._repo = repository
        self._cache = cache
        self._publisher = publisher
        self._audit = audit_service
        self._workspace_builder = workspace_builder
        self._position_manager = position_manager

    async def create_session(
        self,
        *,
        correlation_id: UUID,
        symbol: str,
        direction: str,
        risk_assessment: dict[str, Any],
        recommendation: dict[str, Any],
        research_report: dict[str, Any] | None = None,
        debate_report: dict[str, Any] | None = None,
        market_snapshot: dict[str, Any] | None = None,
        historical_stats: dict[str, Any] | None = None,
        mentor_context: dict[str, Any] | None = None,
    ) -> ReviewSession:
        """Initialize a new review session.

        Enforces the Single Trade Rule: auto-rejects if a position is currently active.
        """
        logger.info("creating_review_session", correlation_id=str(correlation_id), symbol=symbol)

        timeout = int(self._settings.state_user_approval_timeout_seconds)
        created_at = datetime.now(UTC)
        expires_at = created_at + timedelta(seconds=timeout)

        # 1. Build workspace layout
        workspace = self._workspace_builder.build(
            recommendation=recommendation,
            risk_assessment=risk_assessment,
            research_report=research_report,
            debate_report=debate_report,
            market_snapshot=market_snapshot,
            historical_stats=historical_stats,
            mentor_context=mentor_context,
            timeout_seconds=timeout,
        )

        session = ReviewSession(
            correlation_id=correlation_id,
            status=ReviewStatus.CREATED,
            expires_in=timeout,
            created_at=created_at,
            expires_at=expires_at,
            workspace=workspace,
            decision_id=recommendation.get("recommendation_id") or recommendation.get("decision_id"),
            risk_id=risk_assessment.get("assessment_id") or risk_assessment.get("risk_id"),
        )

        # 2. Check Single Trade Rule (live position active)
        has_active = self._position_manager.get_active_position() is not None
        if has_active:
            # Auto-reject: "if there is live position , only analyze that live position"
            session = session.transition_to(ReviewStatus.REJECTED)
            session = session.model_copy(
                update={
                    "rejection_reason": "Auto-rejected: Single Trade Rule (live trade active)",
                    "actioned_at": datetime.now(UTC),
                }
            )
            await self._repo.save_session(session)

            await self._audit.record_audit(
                review_id=session.review_id,
                correlation_id=correlation_id,
                action=ReviewStatus.REJECTED,
                details=session.rejection_reason,
            )

            await self._publisher.publish_rejected(
                review_id=session.review_id,
                correlation_id=correlation_id,
                symbol=symbol,
                rejected_by=UUID("00000000-0000-0000-0000-000000000000"),
                reason=session.rejection_reason,
            )

            # Auto-archive rejected session
            archived = session.transition_to(ReviewStatus.ARCHIVED)
            await self._repo.save_session(archived)
            await self._publisher.publish_updated(
                review_id=session.review_id,
                correlation_id=correlation_id,
                status=ReviewStatus.ARCHIVED,
            )
            return archived

        # Happy path: transition to PENDING
        session = session.transition_to(ReviewStatus.PENDING)
        await self._repo.save_session(session)

        # Cache session & set active pending key in Redis
        await self._cache.cache_workspace(session.review_id, workspace, timeout)
        await self._cache.set_pending(session.review_id, timeout)
        await self._cache.set_countdown(session.review_id, expires_at.timestamp())

        # Record audits
        await self._audit.record_audit(
            review_id=session.review_id,
            correlation_id=correlation_id,
            action=ReviewStatus.CREATED,
            details="Trade review workspace created",
        )
        await self._audit.record_audit(
            review_id=session.review_id,
            correlation_id=correlation_id,
            action=ReviewStatus.PENDING,
            details="Awaiting trader action",
        )

        # Emit events
        await self._publisher.publish_created(
            review_id=session.review_id,
            correlation_id=correlation_id,
            symbol=symbol,
        )
        await self._publisher.publish_updated(
            review_id=session.review_id,
            correlation_id=correlation_id,
            status=ReviewStatus.PENDING,
        )

        # Broadcast over WebSocket
        ws_dto = ReviewWorkspaceDTO(**workspace.model_dump())
        await review_ws_manager.broadcast_event(
            ReviewEventDTO(
                review_id=session.review_id,
                correlation_id=correlation_id,
                status=ReviewStatus.PENDING,
                event="workspace_created",
                workspace=ws_dto,
                message="New trade review pending manual action",
            )
        )

        return session

    async def get_session(self, review_id: UUID) -> ReviewSession | None:
        """Fetch session from DB."""
        return await self._repo.get_session(review_id)

    async def get_pending_session(self) -> ReviewSession | None:
        """Fetch active pending session."""
        return await self._repo.get_pending_session()

    async def get_history(self, limit: int = 50, offset: int = 0) -> list[ReviewSession]:
        """Fetch session history list."""
        return await self._repo.list_history(limit=limit, offset=offset)
