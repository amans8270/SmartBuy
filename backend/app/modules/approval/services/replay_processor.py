"""Replay Processor — reconstructs approval session histories without executing live orders."""

from __future__ import annotations

from uuid import UUID

import structlog

from backend.app.modules.approval.domain.entities import ApprovalSession
from backend.app.modules.approval.repositories.approval_repository import ApprovalRepository

logger = structlog.get_logger(__name__)


class ReplayProcessor:
    """Reconstructs historical approval workflows from database transition logs.

    Ensures exactly-once semantics and does NOT trigger order execution.
    """

    def __init__(self, repository: ApprovalRepository) -> None:
        self._repo = repository

    async def reconstruct_workflow_history(self, correlation_id: UUID) -> list[dict]:
        """Return the sequence of approval states and actions for a workflow.

        Queries the immutable audit database table for the given correlation ID.
        """
        logger.info("replaying_workflow_history", correlation_id=str(correlation_id))

        session = await self._repo.get_session_by_correlation(correlation_id)
        if not session:
            return []

        trail = await self._repo.get_audit_trail(session.approval_id)

        history = []
        for record in trail:
            history.append(
                {
                    "approval_id": str(record.approval_id),
                    "correlation_id": str(record.correlation_id),
                    "action": record.action,
                    "actor_id": str(record.actor_id) if record.actor_id else None,
                    "reason": record.reason,
                    "recorded_at": record.recorded_at.isoformat(),
                    "duration_ms": record.duration_ms,
                    "metadata": record.metadata,
                }
            )

        return history
