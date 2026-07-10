"""Event publisher, subscriber, and facade tests."""

from uuid import uuid4

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.events.event_bus import EventBus
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.shared.events.domain_event import DomainEvent
from pydantic import Field


class DemoEvent(DomainEvent):
    """Typed test event."""

    value: int

    event_name: str = Field(default="DemoEvent")
    source_module: str = Field(default="demo")


async def test_publisher_appends_and_publishes_serialized_event() -> None:
    store = FakeEventStoreRepository()
    rabbitmq = FakeRabbitMQManager()
    publisher = EventPublisher(store, rabbitmq)
    event = DomainEvent(event_name="DemoEvent", correlation_id=uuid4(), source_module="demo")

    await publisher.publish(event)

    assert store.events == [event]
    assert rabbitmq.published == [(event, event.model_dump_json())]


async def test_publisher_records_dlq_when_rabbitmq_publish_fails() -> None:
    store = FakeEventStoreRepository()
    dlq = FakeDeadLetterQueueRepository()
    publisher = EventPublisher(store, BrokenRabbitMQManager(), dlq)  # type: ignore[arg-type]
    event = DomainEvent(event_name="DemoEvent", correlation_id=uuid4(), source_module="demo")

    await publisher.publish(event)

    assert store.events == [event]
    assert dlq.entries[0][0] == event
    assert "RabbitMQ publish failed" in dlq.entries[0][1]
    assert dlq.entries[0][2] == "demo"


async def test_subscriber_decorator_deserializes_payload_and_dispatches() -> None:
    subscriber = DemoSubscriber(
        FakeRabbitMQManager(),  # type: ignore[arg-type]
        FakeDeadLetterQueueRepository(),  # type: ignore[arg-type]
        Settings(environment=Environment.TEST),
    )
    envelope = DomainEvent(
        event_name="DemoEvent",
        correlation_id=uuid4(),
        source_module="demo",
        payload={"value": 42},
    )

    event = subscriber.deserialize(envelope.model_dump_json())
    await subscriber.dispatch(event)

    assert isinstance(event, DemoEvent)
    assert subscriber.seen == [event]


async def test_subscriber_consume_and_stop_manage_queue() -> None:
    rabbitmq = FakeRabbitMQManager()
    subscriber = DemoSubscriber(
        rabbitmq,  # type: ignore[arg-type]
        FakeDeadLetterQueueRepository(),  # type: ignore[arg-type]
        Settings(environment=Environment.TEST),
    )

    await subscriber.consume("demo")
    await subscriber.stop()

    assert rabbitmq.declared_modules == ["demo"]
    assert rabbitmq.queue.consumer is not None
    assert rabbitmq.queue.cancelled_tag == "consumer-1"


async def test_subscriber_acks_on_success() -> None:
    subscriber = DemoSubscriber(
        FakeRabbitMQManager(),  # type: ignore[arg-type]
        FakeDeadLetterQueueRepository(),  # type: ignore[arg-type]
        Settings(environment=Environment.TEST),
    )
    event = DemoEvent(correlation_id=uuid4(), value=7)
    message = FakeMessage(event.model_dump_json().encode())

    await subscriber._on_message(message)  # noqa: SLF001

    assert message.acked is True
    assert message.nacked is False
    assert subscriber.seen[0].value == 7


async def test_subscriber_retries_with_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    monkeypatch.setattr("backend.app.core.events.subscriber.asyncio.sleep", fake_sleep)
    subscriber = FailingSubscriber(
        FakeRabbitMQManager(),  # type: ignore[arg-type]
        FakeDeadLetterQueueRepository(),  # type: ignore[arg-type]
        Settings(
            environment=Environment.TEST,
            event_max_retries=1,
            event_retry_base_delay_seconds=0.25,
        ),
        module="demo",
    )
    event = DemoEvent(correlation_id=uuid4(), value=7)
    message = FakeMessage(event.model_dump_json().encode())

    await subscriber._on_message(message)  # noqa: SLF001

    assert sleeps == [0.25]
    assert message.nacked is True
    assert message.nack_requeue is True


async def test_subscriber_dead_letters_after_max_retries() -> None:
    dlq = FakeDeadLetterQueueRepository()
    subscriber = FailingSubscriber(
        FakeRabbitMQManager(),  # type: ignore[arg-type]
        dlq,  # type: ignore[arg-type]
        Settings(environment=Environment.TEST, event_max_retries=0),
        module="demo",
    )
    event = DemoEvent(correlation_id=uuid4(), value=7)
    message = FakeMessage(event.model_dump_json().encode())

    await subscriber._on_message(message)  # noqa: SLF001

    assert message.nacked is True
    assert message.nack_requeue is False
    assert dlq.entries[0][0].event_id == event.event_id
    assert dlq.entries[0][1] == "handler failed"
    assert dlq.entries[0][2] == "demo"


async def test_event_bus_facade_starts_stops_and_counts_dlq() -> None:
    publisher = FakePublisher()
    rabbitmq = FakeRabbitMQManager()
    dlq = FakeDeadLetterQueueRepository(pending_count=4)
    subscriber = DemoSubscriber(
        rabbitmq,  # type: ignore[arg-type]
        dlq,  # type: ignore[arg-type]
        Settings(environment=Environment.TEST),
    )
    event_bus = EventBus(
        publisher,  # type: ignore[arg-type]
        rabbitmq,  # type: ignore[arg-type]
        dlq,  # type: ignore[arg-type]
    )

    event_bus.register_subscriber("demo", subscriber)
    await event_bus.start_consuming()
    count = await event_bus.get_pending_dlq_count()
    await event_bus.stop_consuming()

    assert event_bus.provide_publisher() is publisher
    assert rabbitmq.connected is True
    assert rabbitmq.declared_modules == ["demo"]
    assert count == 4
    assert rabbitmq.queue.cancelled_tag == "consumer-1"


class DemoSubscriber(EventSubscriber):
    """Subscriber that records demo events."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        self.seen: list[DemoEvent] = []
        super().__init__(*args, **kwargs)

    @handle(DemoEvent)
    async def on_demo(self, event: DemoEvent) -> None:
        self.seen.append(event)


class FailingSubscriber(EventSubscriber):
    """Subscriber that always fails."""

    @handle(DemoEvent)
    async def on_demo(self, _event: DemoEvent) -> None:
        raise RuntimeError("handler failed")


class FakeEventStoreRepository:
    """Fake event store."""

    def __init__(self) -> None:
        self.events: list[DomainEvent] = []

    async def append(self, event: DomainEvent) -> None:
        self.events.append(event)


class FakeDeadLetterQueueRepository:
    """Fake DLQ repository."""

    def __init__(self, pending_count: int = 0) -> None:
        self.pending_count = pending_count
        self.entries: list[tuple[DomainEvent, str, str]] = []

    async def add_to_dlq(self, event: DomainEvent, reason: str, module: str) -> None:
        self.entries.append((event, reason, module))

    async def count_pending(self) -> int:
        return self.pending_count


class FakeRabbitMQManager:
    """Fake RabbitMQ manager."""

    def __init__(self) -> None:
        self.published: list[tuple[DomainEvent, str]] = []
        self.declared_modules: list[str] = []
        self.queue = FakeQueue()
        self.dlq = FakeQueue()
        self.connected = False

    async def connect(self) -> None:
        self.connected = True

    async def publish_json(self, event: DomainEvent, serialized_event: str) -> None:
        self.published.append((event, serialized_event))

    async def declare_module_queues(self, module: str) -> tuple["FakeQueue", "FakeQueue"]:
        self.declared_modules.append(module)
        return self.queue, self.dlq


class BrokenRabbitMQManager(FakeRabbitMQManager):
    """Fake RabbitMQ manager that fails publishing."""

    async def publish_json(self, _event: DomainEvent, _serialized_event: str) -> None:
        raise RuntimeError("rabbit down")


class FakeQueue:
    """Fake RabbitMQ queue."""

    def __init__(self) -> None:
        self.consumer: object | None = None
        self.cancelled_tag: str | None = None

    async def consume(self, callback: object) -> str:
        self.consumer = callback
        return "consumer-1"

    async def cancel(self, tag: str) -> None:
        self.cancelled_tag = tag


class FakeMessage:
    """Fake RabbitMQ message."""

    def __init__(self, body: bytes) -> None:
        self.body = body
        self.acked = False
        self.nacked = False
        self.nack_requeue: bool | None = None

    async def ack(self) -> None:
        self.acked = True

    async def nack(self, *, requeue: bool) -> None:
        self.nacked = True
        self.nack_requeue = requeue


class FakePublisher:
    """Fake publisher."""
