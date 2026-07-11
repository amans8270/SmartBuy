"""Redis cache manager for Debate Engine."""

import json
from typing import Dict, Any, Optional
from uuid import UUID
import structlog

from backend.app.core.redis.manager import RedisManager

logger = structlog.get_logger(__name__)


class DebateCache:
    """Caching layer for live debate sessions and summaries."""

    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 3600) -> None:
        self._redis_manager = redis_manager
        self._ttl = ttl_seconds

    def _get_session_key(self, session_id: UUID) -> str:
        return f"debate:session:{str(session_id)}"

    def _get_summary_key(self, opportunity_id: UUID) -> str:
        return f"debate:summary:{str(opportunity_id)}"

    async def get_session_status(self, session_id: UUID) -> Optional[str]:
        """Get cached debate session status."""
        try:
            client = self._redis_manager.client
            key = self._get_session_key(session_id)
            return await client.get(key)
        except Exception as exc:
            logger.warn("debate_cache_read_session_failed", error=str(exc))
        return None

    async def set_session_status(self, session_id: UUID, status: str) -> None:
        """Cache debate session status."""
        try:
            client = self._redis_manager.client
            key = self._get_session_key(session_id)
            await client.set(key, status, ex=self._ttl)
        except Exception as exc:
            logger.warn("debate_cache_write_session_failed", error=str(exc))

    async def get_cached_summary(self, opportunity_id: UUID) -> Optional[Dict[str, Any]]:
        """Get cached summary of a debate session."""
        try:
            client = self._redis_manager.client
            key = self._get_summary_key(opportunity_id)
            data_str = await client.get(key)
            if data_str:
                return json.loads(data_str)
        except Exception as exc:
            logger.warn("debate_cache_read_summary_failed", error=str(exc))
        return None

    async def cache_summary(self, opportunity_id: UUID, summary_data: Dict[str, Any]) -> None:
        """Cache summary of a debate session."""
        try:
            client = self._redis_manager.client
            key = self._get_summary_key(opportunity_id)
            await client.set(key, json.dumps(summary_data), ex=self._ttl)
        except Exception as exc:
            logger.warn("debate_cache_write_summary_failed", error=str(exc))
