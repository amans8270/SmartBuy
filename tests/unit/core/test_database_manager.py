"""Database manager tests."""

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import ServiceStatus
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import Base, EventStoreRecord


def test_database_engine_is_created_lazily(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = DatabaseManager(Settings(environment=Environment.TEST))
    fake_engine = object()

    def fake_create_async_engine(*_: object, **__: object) -> object:
        return fake_engine

    monkeypatch.setattr(
        "backend.app.core.database.manager.create_async_engine",
        fake_create_async_engine,
    )

    assert manager.engine is fake_engine


def test_database_session_factory_is_created_lazily(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = DatabaseManager(Settings(environment=Environment.TEST))
    fake_factory = object()

    monkeypatch.setattr(manager, "_engine", object())
    monkeypatch.setattr(
        "backend.app.core.database.manager.async_sessionmaker",
        lambda *_args, **_kwargs: fake_factory,
    )

    assert manager.session_factory is fake_factory


async def test_database_health_returns_healthy() -> None:
    manager = DatabaseManager(Settings(environment=Environment.TEST))
    manager._engine = FakeDatabaseEngine()  # noqa: SLF001

    health = await manager.health()

    assert health.status == ServiceStatus.HEALTHY
    assert health.latency_ms is not None


async def test_database_health_returns_unhealthy_on_error() -> None:
    manager = DatabaseManager(Settings(environment=Environment.TEST))
    manager._engine = FakeBrokenDatabaseEngine()  # noqa: SLF001

    health = await manager.health()

    assert health.status == ServiceStatus.UNHEALTHY
    assert "error" in health.details


def test_event_store_model_metadata() -> None:
    assert EventStoreRecord.__tablename__ == "event_store"
    assert "event_store" in Base.metadata.tables
    assert EventStoreRecord.aggregate_id.property.columns[0].nullable is False


class FakeDatabaseConnection:
    """Fake SQLAlchemy async connection."""

    async def __aenter__(self) -> "FakeDatabaseConnection":
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    async def execute(self, _: object) -> None:
        return None


class FakeDatabaseEngine:
    """Fake SQLAlchemy async engine."""

    def connect(self) -> FakeDatabaseConnection:
        return FakeDatabaseConnection()


class FakeBrokenDatabaseEngine:
    """Fake engine that fails on connect."""

    def connect(self) -> FakeDatabaseConnection:
        raise RuntimeError("database down")
