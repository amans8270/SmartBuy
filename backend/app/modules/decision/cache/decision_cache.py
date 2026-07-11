"""Redis caching interface for Decision Department."""

import json
from typing import Dict, Any, Optional
from uuid import UUID
import structlog

from backend.app.core.redis.manager import RedisManager

logger = structlog.get_logger(__name__)


class DecisionCache:
    """Caching layer for live decision sessions, latest recommendations, and win probabilities."""

    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 3600) -> None:
        self._redis_manager = redis_manager
        self._ttl = ttl_seconds

    def _get_decision_key(self, opportunity_id: UUID) -> str:
        return f"decision:report:{str(opportunity_id)}"

    def _get_latest_recommendation_key(self) -> str:
        return "decision:latest_recommendation"

    def _get_probability_key(self, strategy: str) -> str:
        return f"decision:probability:{strategy.lower().replace(' ', '_')}"

    async def get_decision_report(self, opportunity_id: UUID) -> Optional[Dict[str, Any]]:
        """Get cached decision report payload."""
        try:
            client = self._redis_manager.client
            key = self._get_decision_key(opportunity_id)
            data_str = await client.get(key)
            if data_str:
                return json.loads(data_str)
        except Exception as exc:
            logger.warn("decision_cache_read_report_failed", error=str(exc))
        return None

    async def cache_decision_report(self, opportunity_id: UUID, payload: Dict[str, Any]) -> None:
        """Cache decision report payload."""
        try:
            client = self._redis_manager.client
            key = self._get_decision_key(opportunity_id)
            await client.set(key, json.dumps(payload), ex=self._ttl)
        except Exception as exc:
            logger.warn("decision_cache_write_report_failed", error=str(exc))

    async def get_latest_recommendation(self) -> Optional[Dict[str, Any]]:
        """Get latest recommendation details."""
        try:
            client = self._redis_manager.client
            key = self._get_latest_recommendation_key()
            data_str = await client.get(key)
            if data_str:
                return json.loads(data_str)
        except Exception as exc:
            logger.warn("decision_cache_read_latest_failed", error=str(exc))
        return None

    async def cache_latest_recommendation(self, payload: Dict[str, Any]) -> None:
        """Cache latest recommendation details."""
        try:
            client = self._redis_manager.client
            key = self._get_latest_recommendation_key()
            await client.set(key, json.dumps(payload), ex=self._ttl)
        except Exception as exc:
            logger.warn("decision_cache_write_latest_failed", error=str(exc))

    async def get_cached_probability(self, strategy: str) -> Optional[float]:
        """Get cached probability value."""
        try:
            client = self._redis_manager.client
            key = self._get_probability_key(strategy)
            val = await client.get(key)
            if val:
                return float(val)
        except Exception as exc:
            logger.warn("decision_cache_read_probability_failed", error=str(exc))
        return None

    async def cache_probability(self, strategy: str, probability: float) -> None:
        """Cache probability value."""
        try:
            client = self._redis_manager.client
            key = self._get_probability_key(strategy)
            await client.set(key, str(probability), ex=self._ttl)
        except Exception as exc:
            logger.warn("decision_cache_write_probability_failed", error=str(exc))
