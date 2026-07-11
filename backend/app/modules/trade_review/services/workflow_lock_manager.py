"""Workflow lock coordinator preventing race conditions and double actioning."""

from __future__ import annotations

from uuid import UUID

import structlog

from backend.app.modules.trade_review.cache.review_cache import ReviewCache
from backend.app.modules.trade_review.domain.exceptions import WorkflowLockedException

logger = structlog.get_logger(__name__)


class WorkflowLockManager:
    """Acquires and releases distributed workspace action locks."""

    def __init__(self, cache: ReviewCache) -> None:
        self._cache = cache

    async def acquire_lock(self, correlation_id: UUID, ttl_seconds: int = 60) -> None:
        """Attempt to acquire action lock or raise WorkflowLockedException."""
        acquired = await self._cache.acquire_lock(correlation_id, ttl_seconds)
        if not acquired:
            logger.warning("workspace_action_lock_busy", correlation_id=str(correlation_id))
            raise WorkflowLockedException(correlation_id)
        logger.debug("workspace_action_lock_acquired", correlation_id=str(correlation_id))

    async def release_lock(self, correlation_id: UUID) -> None:
        """Release action lock."""
        await self._cache.release_lock(correlation_id)
        logger.debug("workspace_action_lock_released", correlation_id=str(correlation_id))

    async def is_locked(self, correlation_id: UUID) -> bool:
        """Check lock state."""
        return await self._cache.is_locked(correlation_id)
