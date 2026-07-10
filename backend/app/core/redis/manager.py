"""Redis connection manager."""

import asyncio
from time import perf_counter

from redis.asyncio import Redis, from_url

from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import ServiceStatus
from backend.app.shared.schemas.health import DependencyHealth


class RedisManager:
    """Owns Redis client lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Redis | None = None

    @property
    def client(self) -> Redis:
        """Return a lazily initialized Redis client."""

        if self._client is None:
            self._client = from_url(self._settings.redis_url, decode_responses=True)
        return self._client

    async def connect(self) -> None:
        """Initialize the Redis client."""

        _ = self.client

    async def close(self) -> None:
        """Close Redis resources."""

        if self._client is not None:
            await self._client.aclose()
        self._client = None

    async def health(self) -> DependencyHealth:
        """Run a Redis readiness probe."""

        started_at = perf_counter()
        try:
            async with asyncio.timeout(self._settings.health_check_timeout_seconds):
                await self.client.ping()
            return DependencyHealth(
                status=ServiceStatus.HEALTHY,
                latency_ms=(perf_counter() - started_at) * 1000,
            )
        except Exception as exc:
            return DependencyHealth(
                status=ServiceStatus.UNHEALTHY,
                latency_ms=(perf_counter() - started_at) * 1000,
                details={"error": str(exc)},
            )
