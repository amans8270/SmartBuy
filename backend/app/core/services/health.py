"""Health service."""

import asyncio
from collections.abc import Awaitable
from datetime import UTC, datetime

from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import ServiceStatus
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.shared.schemas.health import DependencyHealth, HealthRead


class HealthService:
    """Aggregates dependency readiness for the health endpoint."""

    def __init__(
        self,
        *,
        settings: Settings,
        started_at: datetime,
        database_manager: DatabaseManager,
        redis_manager: RedisManager,
        rabbitmq_manager: RabbitMQManager,
    ) -> None:
        self._settings = settings
        self._started_at = started_at
        self._database_manager = database_manager
        self._redis_manager = redis_manager
        self._rabbitmq_manager = rabbitmq_manager

    async def get_health(self) -> HealthRead:
        """Return application health with all infrastructure dependencies."""

        database, redis, rabbitmq = await asyncio.gather(
            self._safe_dependency_check(self._database_manager.health()),
            self._safe_dependency_check(self._redis_manager.health()),
            self._safe_dependency_check(self._rabbitmq_manager.health()),
        )
        return HealthRead(
            status=self._overall_status([database, redis, rabbitmq]),
            database=database,
            redis=redis,
            rabbitmq=rabbitmq,
            version=self._settings.app_version,
            uptime=self._uptime_seconds(),
        )

    async def _safe_dependency_check(
        self,
        check: Awaitable[DependencyHealth],
    ) -> DependencyHealth:
        try:
            return await asyncio.wait_for(
                check,
                timeout=self._settings.health_check_timeout_seconds,
            )
        except Exception as exc:
            error = str(exc) or exc.__class__.__name__
            return DependencyHealth(status=ServiceStatus.UNHEALTHY, details={"error": error})

    @staticmethod
    def _overall_status(dependencies: list[DependencyHealth]) -> ServiceStatus:
        if any(dependency.status == ServiceStatus.UNHEALTHY for dependency in dependencies):
            return ServiceStatus.UNHEALTHY
        if any(dependency.status == ServiceStatus.DEGRADED for dependency in dependencies):
            return ServiceStatus.DEGRADED
        return ServiceStatus.HEALTHY

    def _uptime_seconds(self) -> float:
        return (datetime.now(UTC) - self._started_at).total_seconds()
