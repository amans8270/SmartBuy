"""Redis and RabbitMQ manager tests."""

import sys
from types import ModuleType, SimpleNamespace
from uuid import uuid4

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import ServiceStatus
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.shared.events.domain_event import DomainEvent


def test_redis_client_is_created_lazily(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = RedisManager(Settings(environment=Environment.TEST))
    fake_client = FakeRedisClient()

    monkeypatch.setattr("backend.app.core.redis.manager.from_url", lambda *_a, **_k: fake_client)

    assert manager.client is fake_client


async def test_redis_connect_health_and_close(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = RedisManager(Settings(environment=Environment.TEST))
    fake_client = FakeRedisClient()
    monkeypatch.setattr("backend.app.core.redis.manager.from_url", lambda *_a, **_k: fake_client)

    await manager.connect()
    health = await manager.health()
    await manager.close()

    assert health.status == ServiceStatus.HEALTHY
    assert fake_client.closed is True


async def test_redis_health_reports_unhealthy(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = RedisManager(Settings(environment=Environment.TEST))
    monkeypatch.setattr(
        "backend.app.core.redis.manager.from_url",
        lambda *_a, **_k: FakeBrokenRedisClient(),
    )

    health = await manager.health()

    assert health.status == ServiceStatus.UNHEALTHY
    assert "error" in health.details


async def test_rabbitmq_connect_publish_health_and_close(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_exchange = FakeExchange()
    fake_channel = FakeChannel(fake_exchange)
    fake_connection = FakeConnection(fake_channel)
    fake_module = build_fake_aio_pika(fake_connection)
    monkeypatch.setitem(sys.modules, "aio_pika", fake_module)

    manager = RabbitMQManager(Settings(environment=Environment.TEST))
    event = DomainEvent(
        event_name="SystemStarted",
        correlation_id=uuid4(),
        source_module="system",
        aggregate_id=uuid4(),
    )

    await manager.connect()
    await manager.publish(event)
    health = await manager.health()
    await manager.close()

    assert health.status == ServiceStatus.HEALTHY
    assert fake_exchange.published_routing_key == "system.systemstarted"
    assert fake_channel.closed is True
    assert fake_connection.closed is True


async def test_rabbitmq_declares_module_event_and_dlq_queues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_exchange = FakeExchange()
    fake_channel = FakeChannel(fake_exchange)
    fake_connection = FakeConnection(fake_channel)
    fake_module = build_fake_aio_pika(fake_connection)
    monkeypatch.setitem(sys.modules, "aio_pika", fake_module)

    manager = RabbitMQManager(Settings(environment=Environment.TEST))

    event_queue, dlq_queue = await manager.declare_module_queues(
        "decision",
        routing_keys=("decision.#",),
    )

    assert event_queue.name == "smartbuy.decision.events"
    assert dlq_queue.name == "smartbuy.decision.dlq"
    assert event_queue.bindings == [(fake_exchange, "decision.#")]
    assert dlq_queue.bindings == [(fake_exchange, "smartbuy.decision.dlq")]
    assert event_queue.arguments == {
        "x-dead-letter-exchange": "smartbuy.events",
        "x-dead-letter-routing-key": "smartbuy.decision.dlq",
    }


async def test_rabbitmq_health_reports_unhealthy(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_module = build_fake_aio_pika(None, error=RuntimeError("rabbitmq down"))
    monkeypatch.setitem(sys.modules, "aio_pika", fake_module)
    manager = RabbitMQManager(Settings(environment=Environment.TEST))

    health = await manager.health()

    assert health.status == ServiceStatus.UNHEALTHY


class FakeRedisClient:
    """Fake Redis client."""

    def __init__(self) -> None:
        self.closed = False

    async def ping(self) -> bool:
        return True

    async def aclose(self) -> None:
        self.closed = True


class FakeBrokenRedisClient(FakeRedisClient):
    """Fake Redis client that fails ping."""

    async def ping(self) -> bool:
        raise RuntimeError("redis down")


class FakeExchange:
    """Fake RabbitMQ exchange."""

    def __init__(self) -> None:
        self.published_routing_key: str | None = None

    async def publish(self, _message: object, routing_key: str) -> None:
        self.published_routing_key = routing_key


class FakeChannel:
    """Fake RabbitMQ channel."""

    def __init__(self, exchange: FakeExchange) -> None:
        self.exchange = exchange
        self.closed = False
        self.queues: dict[str, FakeQueue] = {}

    async def declare_exchange(self, *_args: object, **_kwargs: object) -> FakeExchange:
        return self.exchange

    async def declare_queue(self, name: str, **kwargs: object) -> "FakeQueue":
        queue = FakeQueue(name, kwargs.get("arguments", {}))
        self.queues[name] = queue
        return queue

    async def close(self) -> None:
        self.closed = True


class FakeQueue:
    """Fake RabbitMQ queue."""

    def __init__(self, name: str, arguments: object) -> None:
        self.name = name
        self.arguments = arguments
        self.bindings: list[tuple[FakeExchange, str]] = []

    async def bind(self, exchange: FakeExchange, routing_key: str) -> None:
        self.bindings.append((exchange, routing_key))


class FakeConnection:
    """Fake RabbitMQ connection."""

    def __init__(self, channel: FakeChannel) -> None:
        self._channel = channel
        self.closed = False

    async def channel(self, *_args: object, **_kwargs: object) -> FakeChannel:
        return self._channel

    async def close(self) -> None:
        self.closed = True


def build_fake_aio_pika(
    connection: FakeConnection | None,
    *,
    error: RuntimeError | None = None,
) -> ModuleType:
    """Build a fake aio_pika module."""

    fake_module = ModuleType("aio_pika")

    async def connect_robust(_url: str) -> FakeConnection:
        if error is not None:
            raise error
        if connection is None:
            raise RuntimeError("missing connection")
        return connection

    class Message:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

    fake_module.connect_robust = connect_robust  # type: ignore[attr-defined]
    fake_module.ExchangeType = lambda value: value  # type: ignore[attr-defined]
    fake_module.Message = Message  # type: ignore[attr-defined]
    fake_module.DeliveryMode = SimpleNamespace(PERSISTENT=2)  # type: ignore[attr-defined]
    return fake_module
