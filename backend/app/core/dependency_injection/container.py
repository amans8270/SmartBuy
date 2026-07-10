"""Dependency injection container."""

from datetime import UTC, datetime

from fastapi import Request

from backend.app.core.config.loader import ConfigurationLoader
from backend.app.core.config.settings import Settings
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.events.event_bus import EventBus
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import (
    DeadLetterQueueRepository,
    EventStoreRepository,
)
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.services.health import HealthService
from backend.app.core.services.status import StatusService
from backend.app.core.services.version import VersionService
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.recovery import StateRecoveryService
from backend.app.core.state_machine.repository import StateRepository
from backend.app.core.state_machine.transitions import StateTransitionMatrix


class Container:
    """Application-level dependency injection container."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.started_at = datetime.now(UTC)
        self.configuration_loader = ConfigurationLoader(settings)
        self.database_manager = DatabaseManager(settings)
        self.redis_manager = RedisManager(settings)
        self.rabbitmq_manager = RabbitMQManager(settings)
        self.event_store_repository = EventStoreRepository(self.database_manager)
        self.dead_letter_queue_repository = DeadLetterQueueRepository(self.database_manager)
        self.event_publisher = EventPublisher(
            event_store_repository=self.event_store_repository,
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
        )
        self.event_bus = EventBus(
            publisher=self.event_publisher,
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
        )
        self.state_repository = StateRepository(self.database_manager)
        self.state_transition_matrix = StateTransitionMatrix()
        self.state_machine = StateMachine(
            state_repository=self.state_repository,
            event_publisher=self.event_publisher,
            transition_matrix=self.state_transition_matrix,
            settings=settings,
        )
        self.state_recovery_service = StateRecoveryService(
            state_repository=self.state_repository,
            event_store_repository=self.event_store_repository,
        )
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
