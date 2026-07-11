"""Redis cache manager for review sessions, workspaces, locks, and count-downs."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID

import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.trade_review.domain.entities import ReviewWorkspace

logger = structlog.get_logger(__name__)

# Redis key prefixes
_PREFIX_WORKSPACE = "review:workspace:"
_PREFIX_LOCK = "review:lock:"
_PREFIX_PENDING = "review:pending"
_PREFIX_COUNTDOWN = "review:countdown:"


class ReviewCache:
    """Manages Redis state for trade review sessions, distributed locks, and count-downs."""

    def __init__(self, redis_manager: RedisManager) -> None:
        self._redis = redis_manager

    # ------------------------------------------------------------------
    # Workspace cache
    # ------------------------------------------------------------------

    async def cache_workspace(self, review_id: UUID, workspace: ReviewWorkspace, ttl_seconds: int) -> None:
        """Cache the structured workspace layout in Redis."""
        redis = self._redis.client
        key = f"{_PREFIX_WORKSPACE}{review_id}"
        await redis.setex(key, ttl_seconds + 60, workspace.model_dump_json())
        logger.debug("review_workspace_cached", review_id=str(review_id))

    async def get_workspace(self, review_id: UUID) -> ReviewWorkspace | None:
        """Fetch the cached workspace layout from Redis."""
        redis = self._redis.client
        key = f"{_PREFIX_WORKSPACE}{review_id}"
        raw = await redis.get(key)
        if not raw:
            return None
        try:
            return ReviewWorkspace.model_validate_json(raw)
        except Exception:
            logger.warning("review_workspace_decode_failed", review_id=str(review_id))
            return None

    async def invalidate_workspace(self, review_id: UUID) -> None:
        """Remove cached workspace layout."""
        redis = self._redis.client
        await redis.delete(f"{_PREFIX_WORKSPACE}{review_id}")

    # ------------------------------------------------------------------
    # Pending Review pointer
    # ------------------------------------------------------------------

    async def set_pending(self, review_id: UUID, ttl_seconds: int) -> None:
        """Mark this review ID as the active pending workspace."""
        redis = self._redis.client
        await redis.setex(_PREFIX_PENDING, ttl_seconds + 60, str(review_id))

    async def get_pending_id(self) -> UUID | None:
        """Fetch the ID of the active pending review session."""
        redis = self._redis.client
        raw = await redis.get(_PREFIX_PENDING)
        if not raw:
            return None
        try:
            return UUID(raw)
        except Exception:
            return None

    async def clear_pending(self) -> None:
        """Remove active pending session pointer."""
        redis = self._redis.client
        await redis.delete(_PREFIX_PENDING)

    # ------------------------------------------------------------------
    # Countdown tracking
    # ------------------------------------------------------------------

    async def set_countdown(self, review_id: UUID, expires_at_unix: float) -> None:
        """Cache the absolute expiry timestamp for WebSocket count-down ticks."""
        redis = self._redis.client
        key = f"{_PREFIX_COUNTDOWN}{review_id}"
        ttl = max(1, int(expires_at_unix - datetime.now(UTC).timestamp()) + 10)
        await redis.setex(key, ttl, str(expires_at_unix))

    async def get_expiry_unix(self, review_id: UUID) -> float | None:
        """Fetch cached expiry timestamp."""
        redis = self._redis.client
        key = f"{_PREFIX_COUNTDOWN}{review_id}"
        raw = await redis.get(key)
        if not raw:
            return None
        try:
            return float(raw)
        except Exception:
            return None

    async def clear_countdown(self, review_id: UUID) -> None:
        """Remove cached count-down timestamp."""
        redis = self._redis.client
        await redis.delete(f"{_PREFIX_COUNTDOWN}{review_id}")

    # ------------------------------------------------------------------
    # Workflow Lock (distributed mutex)
    # ------------------------------------------------------------------

    async def acquire_lock(self, correlation_id: UUID, ttl_seconds: int = 120) -> bool:
        """Acquire an atomic distributed lock key to prevent race conditions."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        # SET NX EX
        result = await redis.set(key, "1", nx=True, ex=ttl_seconds)
        return result is not None

    async def release_lock(self, correlation_id: UUID) -> None:
        """Release the review lock key."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        await redis.delete(key)

    async def is_locked(self, correlation_id: UUID) -> bool:
        """Return True if the workflow lock key is active."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        return await redis.exists(key) == 1
