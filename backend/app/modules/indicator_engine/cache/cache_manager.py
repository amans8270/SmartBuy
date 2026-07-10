"""Cache manager for Redis caching with local fallback when Redis is offline."""

import json
import structlog
from typing import Any
from backend.app.core.redis.manager import RedisManager

logger = structlog.get_logger(__name__)


class CacheManager:
    """Manages indicator and options caching with transparent in-memory fallback."""

    def __init__(self, redis_manager: RedisManager, ttl: int = 86400) -> None:
        self._redis = redis_manager
        self._ttl = ttl
        self._local_cache: dict[str, str] = {}

    async def set(self, key: str, value_json: str) -> None:
        """Cache value in Redis, falling back to local memory on failure."""
        try:
            client = self._redis.client
            await client.set(key, value_json, ex=self._ttl)
        except Exception as exc:
            logger.warning(
                "redis_set_failed_falling_back_to_local_cache",
                key=key,
                error=str(exc),
            )
            self._local_cache[key] = value_json

    async def get(self, key: str) -> str | None:
        """Fetch cached value from Redis, falling back to local memory on failure."""
        try:
            client = self._redis.client
            val = await client.get(key)
            if val:
                return val
        except Exception as exc:
            logger.warning(
                "redis_get_failed_falling_back_to_local_cache",
                key=key,
                error=str(exc),
            )
        return self._local_cache.get(key)
