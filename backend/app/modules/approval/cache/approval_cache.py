"""Approval Redis cache — pending sessions, timeouts, and workflow locks."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from uuid import UUID

import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.approval.domain.entities import ApprovalSession

logger = structlog.get_logger(__name__)

# Redis key prefixes
_PREFIX_SESSION = "approval:session:"
_PREFIX_LOCK = "approval:lock:"
_PREFIX_PENDING = "approval:pending"
_PREFIX_COUNTDOWN = "approval:countdown:"


class ApprovalCache:
    """Manages Redis state for approval sessions and workflow locks.

    Keys:
    - ``approval:session:{approval_id}``     — serialized session JSON
    - ``approval:lock:{correlation_id}``     — workflow lock (string "1")
    - ``approval:pending``                   — approval_id of current pending session
    - ``approval:countdown:{approval_id}``   — Unix timestamp of expiry
    """

    def __init__(self, redis_manager: RedisManager) -> None:
        self._redis = redis_manager

    # ------------------------------------------------------------------
    # Session cache
    # ------------------------------------------------------------------

    async def cache_session(self, session: ApprovalSession) -> None:
        """Store session in Redis. TTL is set to expires_in + 60 seconds buffer."""
        redis = self._redis.client
        key = f"{_PREFIX_SESSION}{session.approval_id}"
        ttl = session.expires_in + 60  # 60s buffer after expiry
        await redis.setex(key, ttl, session.model_dump_json())
        logger.debug("approval_session_cached", approval_id=str(session.approval_id))

    async def get_session(self, approval_id: UUID) -> ApprovalSession | None:
        """Return cached session or None."""
        redis = self._redis.client
        key = f"{_PREFIX_SESSION}{approval_id}"
        raw = await redis.get(key)
        if not raw:
            return None
        try:
            return ApprovalSession.model_validate_json(raw)
        except Exception:
            logger.warning("approval_session_cache_decode_error", approval_id=str(approval_id))
            return None

    async def invalidate_session(self, approval_id: UUID) -> None:
        """Remove a session from cache."""
        redis = self._redis.client
        await redis.delete(f"{_PREFIX_SESSION}{approval_id}")

    # ------------------------------------------------------------------
    # Pending session pointer
    # ------------------------------------------------------------------

    async def set_pending(self, approval_id: UUID, ttl_seconds: int) -> None:
        """Mark an approval ID as the currently pending session."""
        redis = self._redis.client
        await redis.setex(_PREFIX_PENDING, ttl_seconds + 60, str(approval_id))

    async def get_pending_id(self) -> UUID | None:
        """Return the approval_id of the currently pending session, or None."""
        redis = self._redis.client
        raw = await redis.get(_PREFIX_PENDING)
        if not raw:
            return None
        try:
            return UUID(raw)
        except Exception:
            return None

    async def clear_pending(self) -> None:
        """Remove the pending session pointer."""
        redis = self._redis.client
        await redis.delete(_PREFIX_PENDING)

    # ------------------------------------------------------------------
    # Countdown / expiry tracking
    # ------------------------------------------------------------------

    async def set_countdown(self, approval_id: UUID, expires_at_unix: float) -> None:
        """Store the absolute expiry Unix timestamp for countdown broadcasting."""
        redis = self._redis.client
        key = f"{_PREFIX_COUNTDOWN}{approval_id}"
        ttl = max(1, int(expires_at_unix - datetime.now(UTC).timestamp()) + 10)
        await redis.setex(key, ttl, str(expires_at_unix))

    async def get_expiry_unix(self, approval_id: UUID) -> float | None:
        """Return the stored expiry Unix timestamp, or None."""
        redis = self._redis.client
        key = f"{_PREFIX_COUNTDOWN}{approval_id}"
        raw = await redis.get(key)
        if not raw:
            return None
        try:
            return float(raw)
        except Exception:
            return None

    async def clear_countdown(self, approval_id: UUID) -> None:
        """Remove the countdown entry."""
        redis = self._redis.client
        await redis.delete(f"{_PREFIX_COUNTDOWN}{approval_id}")

    # ------------------------------------------------------------------
    # Workflow lock (distributed mutex)
    # ------------------------------------------------------------------

    async def acquire_lock(
        self,
        correlation_id: UUID,
        ttl_seconds: int = 300,
    ) -> bool:
        """Attempt to acquire an exclusive workflow lock.

        Returns True if the lock was successfully acquired, False if
        another process already holds it.
        """
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        # SET NX EX — atomic compare-and-set
        result = await redis.set(key, "1", nx=True, ex=ttl_seconds)
        acquired = result is not None
        logger.debug(
            "workflow_lock_acquire_attempt",
            correlation_id=str(correlation_id),
            acquired=acquired,
        )
        return acquired

    async def release_lock(self, correlation_id: UUID) -> None:
        """Release the workflow lock for a correlation_id."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        await redis.delete(key)
        logger.debug("workflow_lock_released", correlation_id=str(correlation_id))

    async def is_locked(self, correlation_id: UUID) -> bool:
        """Return True if a workflow lock is currently held."""
        redis = self._redis.client
        key = f"{_PREFIX_LOCK}{correlation_id}"
        return await redis.exists(key) == 1
