"""RabbitMQ manager and event bus adapter."""

import asyncio
from time import perf_counter
from typing import Any

from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import ServiceStatus
from backend.app.shared.events.domain_event import DomainEvent
from backend.app.shared.interfaces.event_bus import EventBus
from backend.app.shared.schemas.health import DependencyHealth


class RabbitMQManager(EventBus):
    """RabbitMQ connection manager implementing the event bus interface."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._connection: Any | None = None
        self._channel: Any | None = None
        self._exchange: Any | None = None

    async def connect(self) -> None:
        """Connect to RabbitMQ and declare the configured exchange."""

        if self._exchange is not None:
            return
        import aio_pika
        from aio_pika import ExchangeType

        self._connection = await aio_pika.connect_robust(self._settings.rabbitmq_url)
        self._channel = await self._connection.channel(publisher_confirms=True)
        self._exchange = await self._channel.declare_exchange(
            self._settings.rabbitmq_exchange_name,
            type=ExchangeType(self._settings.rabbitmq_exchange_type),
            durable=True,
        )

    async def publish(self, event: DomainEvent) -> None:
        """Publish a domain event to RabbitMQ."""

        await self.publish_json(event, event.model_dump_json())

    async def publish_json(self, event: DomainEvent, serialized_event: str) -> None:
        """Publish a serialized domain event to RabbitMQ."""

        await self.connect()
        if self._exchange is None:
            raise RuntimeError("RabbitMQ exchange is not initialized")

        import aio_pika

        message = aio_pika.Message(
            body=serialized_event.encode("utf-8"),
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            correlation_id=str(event.correlation_id),
            message_id=str(event.event_id),
            headers={
                "event_id": str(event.event_id),
                "event_name": event.event_name,
                "source_module": event.source_module,
                "aggregate_id": str(event.aggregate_id) if event.aggregate_id else None,
            },
        )
        await self._exchange.publish(message, routing_key=event.routing_key)

    async def declare_module_queues(
        self,
        module: str,
        *,
        routing_keys: tuple[str, ...] = ("#",),
    ) -> tuple[Any, Any]:
        """Declare the module event queue and its dead-letter queue."""

        await self.connect()
        if self._channel is None or self._exchange is None:
            raise RuntimeError("RabbitMQ channel is not initialized")

        queue_name = f"smartbuy.{module}.events"
        dlq_name = f"smartbuy.{module}.dlq"
        dlq_queue = await self._channel.declare_queue(dlq_name, durable=True)
        await dlq_queue.bind(self._exchange, routing_key=dlq_name)
        event_queue = await self._channel.declare_queue(
            queue_name,
            durable=True,
            arguments={
                "x-dead-letter-exchange": self._settings.rabbitmq_exchange_name,
                "x-dead-letter-routing-key": dlq_name,
            },
        )
        for routing_key in routing_keys:
            await event_queue.bind(self._exchange, routing_key=routing_key)
        return event_queue, dlq_queue

    async def health(self) -> DependencyHealth:
        """Run a RabbitMQ readiness probe."""

        started_at = perf_counter()
        try:
            async with asyncio.timeout(self._settings.health_check_timeout_seconds):
                await self.connect()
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

    async def close(self) -> None:
        """Close RabbitMQ resources."""

        if self._channel is not None:
            await self._channel.close()
        if self._connection is not None:
            await self._connection.close()
        self._exchange = None
        self._channel = None
        self._connection = None
