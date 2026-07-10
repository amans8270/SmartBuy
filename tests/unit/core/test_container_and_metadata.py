"""Container and event metadata tests."""

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.core.events import metadata
from backend.app.core.events.event_bus import EventBus
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import (
    DeadLetterQueueRepository,
    EventStoreRepository,
)
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.recovery import StateRecoveryService
from backend.app.core.state_machine.repository import StateRepository
from backend.app.modules.constitution.services.audit_service import ConstitutionAuditService
from backend.app.modules.constitution.services.constitution_engine import ConstitutionEngine


async def test_container_startup_connects_external_managers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(environment=Environment.TEST, startup_connect_external=True)
    container = Container(settings)
    calls: list[str] = []

    async def database_connect() -> None:
        calls.append("database")

    async def redis_connect() -> None:
        calls.append("redis")

    async def rabbitmq_connect() -> None:
        calls.append("rabbitmq")

    async def mock_init_strategies() -> None:
        pass

    async def mock_market_start() -> None:
        pass

    monkeypatch.setattr(container.database_manager, "connect", database_connect)
    monkeypatch.setattr(container.redis_manager, "connect", redis_connect)
    monkeypatch.setattr(container.rabbitmq_manager, "connect", rabbitmq_connect)
    monkeypatch.setattr(container.strategy_engine, "initialize_strategies", mock_init_strategies)
    monkeypatch.setattr(container.market_data_service, "start", mock_market_start)

    await container.startup()

    assert calls == ["database", "redis", "rabbitmq"]


async def test_container_shutdown_closes_managers(monkeypatch: pytest.MonkeyPatch) -> None:
    container = Container(Settings(environment=Environment.TEST))
    calls: list[str] = []

    async def database_close() -> None:
        calls.append("database")

    async def redis_close() -> None:
        calls.append("redis")

    async def rabbitmq_close() -> None:
        calls.append("rabbitmq")

    monkeypatch.setattr(container.database_manager, "close", database_close)
    monkeypatch.setattr(container.redis_manager, "close", redis_close)
    monkeypatch.setattr(container.rabbitmq_manager, "close", rabbitmq_close)

    await container.shutdown()

    assert calls == ["rabbitmq", "redis", "database"]
    assert container.uptime_seconds >= 0


def test_get_container_raises_when_missing() -> None:
    class AppState:
        container = None

    class App:
        state = AppState()

    class Request:
        app = App()

    with pytest.raises(RuntimeError):
        get_container(Request())  # type: ignore[arg-type]


def test_container_provides_event_bus_and_state_machine_dependencies() -> None:
    container = Container(Settings(environment=Environment.TEST))

    assert isinstance(container.event_store_repository, EventStoreRepository)
    assert isinstance(container.dead_letter_queue_repository, DeadLetterQueueRepository)
    assert isinstance(container.event_publisher, EventPublisher)
    assert isinstance(container.event_bus, EventBus)
    assert isinstance(container.state_repository, StateRepository)
    assert isinstance(container.state_machine, StateMachine)
    assert isinstance(container.state_recovery_service, StateRecoveryService)
    assert isinstance(container.constitution_engine, ConstitutionEngine)
    assert isinstance(container.constitution_audit_service, ConstitutionAuditService)


def test_current_event_metadata_uses_correlation_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(metadata, "get_correlation_id", lambda: "corr-1")

    assert metadata.current_event_metadata() == {"correlation_id": "corr-1"}


def test_current_event_metadata_returns_empty_without_correlation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(metadata, "get_correlation_id", lambda: None)

    assert metadata.current_event_metadata() == {}
