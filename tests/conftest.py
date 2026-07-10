"""Test fixtures."""

from collections.abc import Iterator

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.main import create_application
from fastapi import FastAPI


@pytest.fixture
def test_settings() -> Settings:
    """Return deterministic test settings."""

    return Settings(
        environment=Environment.TEST,
        database_url="postgresql+asyncpg://smartbuy:smartbuy@localhost:5432/smartbuy",
        redis_url="redis://localhost:6379/0",
        rabbitmq_url="amqp://smartbuy:smartbuy@localhost:5672/",
        startup_connect_external=False,
        health_check_timeout_seconds=0.01,
    )


@pytest.fixture
def app(test_settings: Settings) -> Iterator[FastAPI]:
    """Return an application instance."""

    yield create_application(test_settings)
