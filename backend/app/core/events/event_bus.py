"""Main event-bus facade."""

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber
from backend.app.core.rabbitmq.manager import RabbitMQManager

logger = structlog.get_logger(__name__)


class EventBus:
    """Facade for publishing events and managing module subscribers."""

    def __init__(
        self,
        publisher: EventPublisher,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
    ) -> None:
        self._publisher = publisher
        self._rabbitmq_manager = rabbitmq_manager
        self._dead_letter_repository = dead_letter_repository
        self._subscribers: dict[str, EventSubscriber] = {}
        self._is_consuming = False

    def provide_publisher(self) -> EventPublisher:
        """Return the event publisher."""

        return self._publisher

    def register_subscriber(self, module: str, subscriber: EventSubscriber) -> None:
        """Register a subscriber for a module queue."""

        self._subscribers[module] = subscriber
        logger.info("event_subscriber_registered", module=module)

    async def start_consuming(self) -> None:
        """Start all registered subscribers."""

        await self._rabbitmq_manager.connect()
        for module, subscriber in self._subscribers.items():
            await subscriber.consume(module)
        self._is_consuming = True
        logger.info("event_bus_consuming_started", subscriber_count=len(self._subscribers))

    async def stop_consuming(self) -> None:
        """Stop all active subscribers."""

        for subscriber in self._subscribers.values():
            await subscriber.stop()
        self._is_consuming = False
        logger.info("event_bus_consuming_stopped")

    async def get_pending_dlq_count(self) -> int:
        """Return the count of pending dead-letter entries."""

        return await self._dead_letter_repository.count_pending()
