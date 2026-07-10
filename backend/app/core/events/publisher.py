"""Domain event publisher backed by PostgreSQL and RabbitMQ."""

import structlog

from backend.app.core.events.repositories import (
    DeadLetterQueueRepository,
    EventStoreRepository,
)
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.shared.events.domain_event import DomainEvent

logger = structlog.get_logger(__name__)


class EventPublisher:
    """Persist and publish domain events."""

    def __init__(
        self,
        event_store_repository: EventStoreRepository,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository | None = None,
    ) -> None:
        self._event_store_repository = event_store_repository
        self._rabbitmq_manager = rabbitmq_manager
        self._dead_letter_repository = dead_letter_repository

    async def publish(self, event: DomainEvent) -> None:
        """Serialize, persist, and publish an event.

        Event-store append failures are raised because the event was not made
        durable. RabbitMQ failures are logged and copied to the DLQ repository
        so callers do not lose the committed event.
        """

        serialized_event = event.model_dump_json()
        await self._event_store_repository.append(event)

        try:
            await self._rabbitmq_manager.publish_json(event, serialized_event)
        except Exception as exc:  # pragma: no cover - exercised through repository fallback tests
            logger.exception(
                "event_publish_failed",
                event_id=str(event.event_id),
                event_name=event.event_name,
                routing_key=event.routing_key,
                error=str(exc),
            )
            if self._dead_letter_repository is not None:
                try:
                    await self._dead_letter_repository.add_to_dlq(
                        event,
                        reason=f"RabbitMQ publish failed: {exc}",
                        module=event.source_module,
                    )
                except Exception as dlq_exc:
                    logger.exception(
                        "event_publish_dlq_record_failed",
                        event_id=str(event.event_id),
                        event_name=event.event_name,
                        error=str(dlq_exc),
                    )
            return

        logger.info(
            "event_published",
            event_id=str(event.event_id),
            event_name=event.event_name,
            routing_key=event.routing_key,
            source_module=event.source_module,
            correlation_id=str(event.correlation_id),
        )
