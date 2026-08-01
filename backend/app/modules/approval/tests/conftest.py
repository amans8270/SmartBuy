"""Fixtures for the approval module tests with unique database isolation per test."""

import os
import sys
import asyncio
import uuid
from unittest.mock import AsyncMock, MagicMock

# Force safe test environment variables before anything else loads
os.environ["SMARTBUY_STARTUP_CONNECT_EXTERNAL"] = "False"
os.environ["SMARTBUY_REDIS_URL"] = "redis://127.0.0.1:6379/0"
os.environ["SMARTBUY_RABBITMQ_URL"] = "amqp://guest:guest@127.0.0.1:5672/"

import pytest
from fastapi import FastAPI

from backend.app.main import create_application
from backend.app.core.config.settings import Settings, get_settings
from backend.app.core.config.environment import Environment


class MockRedis:
    """Mock Redis client in-memory double."""

    def __init__(self):
        self._store = {}

    async def get(self, key):
        return self._store.get(str(key))

    async def set(self, key, value, nx=False, ex=None):
        if nx and str(key) in self._store:
            return None
        self._store[str(key)] = str(value)
        return True

    async def setex(self, key, ttl, value):
        self._store[str(key)] = str(value)
        return True

    async def delete(self, key):
        self._store.pop(str(key), None)
        return 1

    async def exists(self, key):
        return 1 if str(key) in self._store else 0

    async def ping(self):
        return True

    async def aclose(self):
        pass


@pytest.fixture
def app() -> FastAPI:
    """FastAPI test application fixture with isolated temp DB."""
    get_settings.cache_clear()
    
    # Generate unique database file to prevent cross-test lock contention and pollution on Windows
    db_id = uuid.uuid4().hex
    db_file = f"test_temp_{db_id}.db"

    settings = Settings(
        environment=Environment.TEST,
        startup_connect_external=False,
        database_url=f"sqlite+aiosqlite:///{db_file}",
        redis_url="redis://127.0.0.1:6379/0",
        rabbitmq_url="amqp://guest:guest@127.0.0.1:5672/",
    )
    application = create_application(settings)
    
    from backend.app.api.dependencies import get_current_user_id
    application.dependency_overrides[get_current_user_id] = lambda: uuid.UUID("00000000-0000-0000-0000-000000000001")

    # The v1 API router requires a DB-backed user; tests substitute a stub admin.
    from backend.app.api.dependencies import get_current_user
    from backend.app.modules.auth.domain.entities import User
    from backend.app.modules.auth.domain.enums import UserRole
    from datetime import UTC, datetime

    application.dependency_overrides[get_current_user] = lambda: User(
        id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
        username="test_admin",
        email="test_admin@smartbuy.test",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    
    from backend.app.core.dependency_injection.container import Container
    container = Container(settings)
    
    # Inject Mock Redis client
    mock_redis = MockRedis()
    container.redis_manager._client = mock_redis
    
    application.state.container = container
    
    # Create all tables in temp SQLite database
    async def create_tables():
        from backend.app.core.database.models import Base
        engine = container.database_manager.engine
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor() as executor:
            executor.submit(lambda: asyncio.run(create_tables())).result()
    else:
        asyncio.run(create_tables())
        
    yield application

    # Cleanup DB file after test runs
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except Exception:
            pass
