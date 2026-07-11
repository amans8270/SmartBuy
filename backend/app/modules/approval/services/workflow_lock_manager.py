"""Workflow Lock Manager — prevents concurrent approval, duplicate submission, and double-clicks."""

from __future__ import annotations

from uuid import UUID

import structlog

from backend.app.modules.approval.cache.approval_cache import ApprovalCache
from backend.app.modules.approval.domain.exceptions import WorkflowLockedException

logger = structlog.get_logger(__name__)


class WorkflowLockManager:
    """Acquires and releases workflow-level distributed locks.

    Ensures exactly-once approval semantics per correlation_id / session.
    """

    def __init__(self, cache: ApprovalCache) -> None:
        self._cache = cache

    async def acquire_lock(self, correlation_id: UUID, ttl_seconds: int = 120) -> None:
        """Attempt to acquire a workflow lock. Raises WorkflowLockedException if held."""
        acquired = await self._cache.acquire_lock(correlation_id, ttl_seconds)
        if not acquired:
            logger.warning(
                "workflow_lock_busy",
                correlation_id=str(correlation_id),
            )
            raise WorkflowLockedException(correlation_id)
        logger.info(
            "workflow_lock_acquired",
            correlation_id=str(correlation_id),
            ttl=ttl_seconds,
        )

    async def release_lock(self, correlation_id: UUID) -> None:
        """Release a workflow lock."""
        await self._cache.release_lock(correlation_id)
        logger.info(
            "workflow_lock_released",
            correlation_id=str(correlation_id),
        )

    async def is_locked(self, correlation_id: UUID) -> bool:
        """Return True if the workflow lock is currently held."""
        return await self._cache.is_locked(correlation_id)
