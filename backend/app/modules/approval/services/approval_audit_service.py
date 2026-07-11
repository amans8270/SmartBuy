"""Approval Audit Service — records all human interactions and state transitions for auditing."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog

from backend.app.modules.approval.domain.entities import ApprovalAuditRecord
from backend.app.modules.approval.repositories.approval_repository import ApprovalRepository

logger = structlog.get_logger(__name__)


class ApprovalAuditService:
    """Manages append-only immutable audit trail recording for approval sessions."""

    def __init__(self, repository: ApprovalRepository) -> None:
        self._repo = repository

    async def record_action(
        self,
        *,
        approval_id: UUID,
        correlation_id: UUID,
        action: str,
        actor_id: UUID | None = None,
        trader_ip: str | None = None,
        reason: str | None = None,
        decision_id: UUID | None = None,
        risk_id: UUID | None = None,
        duration_ms: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ApprovalAuditRecord:
        """Create and persist an immutable ApprovalAuditRecord."""
        record = ApprovalAuditRecord(
            approval_id=approval_id,
            correlation_id=correlation_id,
            action=action,
            actor_id=actor_id,
            trader_ip=trader_ip,
            reason=reason,
            decision_id=decision_id,
            risk_id=risk_id,
            duration_ms=duration_ms,
            recorded_at=datetime.now(UTC),
            metadata=metadata or {},
        )
        await self._repo.save_audit(record)
        logger.info(
            "approval_action_audited",
            approval_id=str(approval_id),
            correlation_id=str(correlation_id),
            action=action,
            reason=reason,
        )
        return record

    async def get_trail(self, approval_id: UUID) -> list[ApprovalAuditRecord]:
        """Retrieve the complete audit trail for a session."""
        return await self._repo.get_audit_trail(approval_id)
