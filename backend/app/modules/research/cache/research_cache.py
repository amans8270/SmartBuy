"""Redis caching interface for Research Department."""

import json
from typing import Dict, Any, List, Optional
from uuid import UUID
import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.research.domain.entities import EvidenceGraph, AgentStats

logger = structlog.get_logger(__name__)


class ResearchCache:
    """Caching boundary for active research sessions, routing decisions, and agent health diagnostics."""

    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 3600) -> None:
        self._redis_manager = redis_manager
        self._ttl = ttl_seconds

    def _get_session_key(self, session_id: UUID) -> str:
        return f"research:session:{str(session_id)}"

    def _get_routing_key(self, strategy: str) -> str:
        return f"research:routing:{strategy.lower().replace(' ', '_')}"

    def _get_health_key(self) -> str:
        return "research:agents:health"

    async def get_session_status(self, session_id: UUID) -> Optional[str]:
        """Fetch active session status."""
        try:
            client = self._redis_manager.client
            key = self._get_session_key(session_id)
            return await client.get(key)
        except Exception as exc:
            logger.warn("research_cache_read_session_failed", error=str(exc))
        return None

    async def set_session_status(self, session_id: UUID, status: str) -> None:
        """Cache active session status."""
        try:
            client = self._redis_manager.client
            key = self._get_session_key(session_id)
            await client.set(key, status, ex=self._ttl)
        except Exception as exc:
            logger.warn("research_cache_write_session_failed", error=str(exc))

    async def get_cached_routing(self, strategy: str) -> Optional[List[str]]:
        """Get cached routing agents list for a strategy."""
        try:
            client = self._redis_manager.client
            key = self._get_routing_key(strategy)
            data_str = await client.get(key)
            if data_str:
                return json.loads(data_str)
        except Exception as exc:
            logger.warn("research_cache_read_routing_failed", error=str(exc))
        return None

    async def cache_routing(self, strategy: str, agents: List[str]) -> None:
        """Cache routed agents for a strategy."""
        try:
            client = self._redis_manager.client
            key = self._get_routing_key(strategy)
            await client.set(key, json.dumps(agents), ex=self._ttl)
        except Exception as exc:
            logger.warn("research_cache_write_routing_failed", error=str(exc))

    async def cache_agent_health(self, health_stats: List[Dict[str, Any]]) -> None:
        """Cache aggregate agent health metrics."""
        try:
            client = self._redis_manager.client
            key = self._get_health_key()
            await client.set(key, json.dumps(health_stats), ex=self._ttl)
        except Exception as exc:
            logger.warn("research_cache_write_health_failed", error=str(exc))
