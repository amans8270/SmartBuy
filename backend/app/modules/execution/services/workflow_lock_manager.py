"""Lock manager for execution workflow synchronization and duplicate prevention."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import structlog

from backend.app.modules.execution.cache.execution_cache import ExecutionCache
from backend.app.modules.execution.domain.entities import ExecutionLock
from backend.app.modules.execution.domain.exceptions import DuplicateExecutionException
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository

logger = structlog.get_logger(__name__)


class WorkflowLockManager:
    """Acquires and releases execution locks in Redis and Database to guarantee exactly-once execution."""

    def __init__(self, cache: ExecutionCache, repository: ExecutionRepository) -> None:
        self._cache = cache
        self._repo = repository

    async def acquire_lock(self, correlation_id: UUID, execution_id: UUID, ttl_seconds: int = 600) -> None:
        """Acquire distributed execution lock for the correlation ID. Raises DuplicateExecutionException if active."""
        # 1. Check Redis lock
        redis_acquired = await self._cache.cache_lock(correlation_id, execution_id, ttl_seconds)
        if not redis_acquired:
            logger.warning("redis_execution_lock_failed", correlation_id=str(correlation_id))
            raise DuplicateExecutionException(correlation_id)

        # 2. Check Database lock
        lock_entity = ExecutionLock(
            execution_id=execution_id,
            correlation_id=correlation_id,
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
        )
        db_acquired = await self._repo.acquire_lock(lock_entity)
        if not db_acquired:
            # Clean up Redis lock if DB lock failed
            await self._cache.release_lock(correlation_id)
            logger.warning("db_execution_lock_failed", correlation_id=str(correlation_id))
            raise DuplicateExecutionException(correlation_id)

        logger.info("execution_lock_acquired", correlation_id=str(correlation_id), execution_id=str(execution_id))

    async def release_lock(self, correlation_id: UUID) -> None:
        """Release the lock in Redis and Database."""
        await self._cache.release_lock(correlation_id)
        await self._repo.release_lock(correlation_id)
        logger.info("execution_lock_released", correlation_id=str(correlation_id))

    async def is_locked(self, correlation_id: UUID) -> bool:
        """Check if correlation ID has an active lock."""
        # Check Redis first
        if await self._cache.is_locked(correlation_id):
            return True
        # Fallback to Database
        db_lock = await self._repo.get_lock(correlation_id)
        return db_lock is not None
