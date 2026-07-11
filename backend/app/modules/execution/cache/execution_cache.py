"""Redis cache manager for Execution Engine sessions, locks, and status checks."""

from __future__ import annotations

import json
from typing import Optional
from uuid import UUID

import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.execution.domain.entities import ExecutionSession

logger = structlog.get_logger(__name__)

# Key prefixes
_PREFIX_SESSION = "execution:session:"
_PREFIX_LOCK = "execution:lock:"
_PREFIX_STATUS = "execution:status:"


class ExecutionCache:
    """Manages Redis state for execution sessions, distributed submission locks, and status caching."""

    def __init__(self, redis_manager: RedisManager) -> None:
        self._redis = redis_manager

    # ------------------------------------------------------------------
    # Session Caching
    # ------------------------------------------------------------------

    async def cache_session(self, session: ExecutionSession, ttl_seconds: int = 1800) -> None:
        """Cache execution session in Redis (TTL defaults to 30 mins)."""
        redis = self._redis.client
        key = f"{_PREFIX_SESSION}{session.execution_id}"
        await redis.setex(key, ttl_seconds, session.model_dump_json())
        logger.debug("execution_session_cached", execution_id=str(session.execution_id))

    async def get_session(self, execution_id: UUID) -> Optional[ExecutionSession]:
        """Fetch cached execution session from Redis."""
        redis = self._redis.client
        key = f"{_PREFIX_SESSION}{execution_id}"
        raw = await redis.get(key)
        if not raw:
            return None
        try:
            return ExecutionSession.model_validate_json(raw)
        except Exception as exc:
            logger.warning("execution_session_decode_failed", execution_id=str(execution_id), error=str(exc))
            return None

    async def invalidate_session(self, execution_id: UUID) -> None:
        """Remove cached execution session."""
        redis = self._redis.client
        await redis.delete(f"{_PREFIX_SESSION}{execution_id}")

    # ------------------------------------------------------------------
    # Idempotency Submission Locks
    # ------------------------------------------------------------------

    async def cache_lock(self, correlation_id: UUID, execution_id: UUID, ttl_seconds: int = 600) -> bool:
        """Acquire a distributed execution lock in Redis for the correlation ID. Returns True if successful."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        # Set if not exists (NX)
        success = await redis.set(key, str(execution_id), ex=ttl_seconds, nx=True)
        if success:
            logger.debug("execution_lock_acquired_in_redis", correlation_id=str(correlation_id), execution_id=str(execution_id))
            return True
        return False

    async def is_locked(self, correlation_id: UUID) -> bool:
        """Check if correlation ID has an active lock in Redis."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        raw = await redis.get(key)
        return raw is not None

    async def release_lock(self, correlation_id: UUID) -> None:
        """Release the Redis lock for the correlation ID."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        await redis.delete(key)
        logger.debug("execution_lock_released_in_redis", correlation_id=str(correlation_id))

    # ------------------------------------------------------------------
    # Order Status Caching
    # ------------------------------------------------------------------

    async def cache_latest_status(self, order_id: UUID, status: str, ttl_seconds: int = 3600) -> None:
        """Cache the latest known status of a specific order."""
        redis = self._redis.client
        key = f"{_PREFIX_STATUS}{order_id}"
        await redis.setex(key, ttl_seconds, status)

    async def get_latest_status(self, order_id: UUID) -> Optional[str]:
        """Fetch the latest cached status of a specific order."""
        redis = self._redis.client
        key = f"{_PREFIX_STATUS}{order_id}"
        raw = await redis.get(key)
        if raw and isinstance(raw, bytes):
            return raw.decode("utf-8")
        return raw
