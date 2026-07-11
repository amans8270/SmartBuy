"""Audit service maintaining immutable audit logging trails."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog

from backend.app.modules.trade_review.domain.entities import ReviewAuditRecord
from backend.app.modules.trade_review.repositories.review_repository import ReviewRepository

logger = structlog.get_logger(__name__)


class AuditService:
    """Manages append-only immutable audit trail persistence for review workspaces."""

    def __init__(self, repository: ReviewRepository) -> None:
        self._repo = repository

    async def record_audit(
        self,
        *,
        review_id: UUID,
        correlation_id: UUID,
        action: str,
        actor_id: UUID | None = None,
        trader_ip: str | None = None,
        details: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ReviewAuditRecord:
        """Create and write an audit trail record to database."""
        record = ReviewAuditRecord(
            review_id=review_id,
            correlation_id=correlation_id,
            action=action,
            actor_id=actor_id,
            trader_ip=trader_ip,
            details=details,
            recorded_at=datetime.now(UTC),
            metadata=metadata or {},
        )
        await self._repo.save_audit(record)
        logger.info(
            "review_workspace_audited",
            review_id=str(review_id),
            correlation_id=str(correlation_id),
            action=action,
            details=details,
        )
        return record

    async def get_trail(self, review_id: UUID) -> list[ReviewAuditRecord]:
        """Fetch audit log list."""
        return await self._repo.get_audit_trail(review_id)
