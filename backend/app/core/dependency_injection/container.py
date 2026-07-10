"""Dependency injection container."""

from datetime import UTC, datetime

from fastapi import Request

from backend.app.core.config.loader import ConfigurationLoader
from backend.app.core.config.settings import Settings
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.services.health import HealthService
from backend.app.core.services.status import StatusService
from backend.app.core.services.version import VersionService


class Container:
    """Application-level dependency injection container."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.started_at = datetime.now(UTC)
        self.configuration_loader = ConfigurationLoader(settings)
        self.database_manager = DatabaseManager(settings)
        self.redis_manager = RedisManager(settings)
        self.rabbitmq_manager = RabbitMQManager(settings)
        self.version_service = VersionService(settings)
        self.status_service = StatusService(settings=settings, started_at=self.started_at)
        self.health_service = HealthService(
            settings=settings,
            started_at=self.started_at,
            database_manager=self.database_manager,
            redis_manager=self.redis_manager,
            rabbitmq_manager=self.rabbitmq_manager,
        )

    @property
    def uptime_seconds(self) -> float:
        """Return process uptime in seconds."""

        return (datetime.now(UTC) - self.started_at).total_seconds()

    async def startup(self) -> None:
        """Start infrastructure managers when configured to fail fast."""

        if self.settings.startup_connect_external:
            await self.database_manager.connect()
            await self.redis_manager.connect()
            await self.rabbitmq_manager.connect()

    async def shutdown(self) -> None:
        """Close infrastructure resources in reverse dependency order."""

        await self.rabbitmq_manager.close()
        await self.redis_manager.close()
        await self.database_manager.close()


def get_container(request: Request) -> Container:
    """Resolve the request container from FastAPI application state."""

    container = getattr(request.app.state, "container", None)
    if not isinstance(container, Container):
        raise RuntimeError("Application container is not initialized")
    return container
