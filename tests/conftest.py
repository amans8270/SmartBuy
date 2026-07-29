"""Pytest configuration and mocks."""

import os
import sys
import asyncio

# Force safe test environment variables before anything else loads
os.environ["SMARTBUY_ENVIRONMENT"] = "test"
os.environ["SMARTBUY_STARTUP_CONNECT_EXTERNAL"] = "False"
os.environ["SMARTBUY_DATABASE_URL"] = "sqlite+aiosqlite:///test_temp.db"
os.environ["SMARTBUY_REDIS_URL"] = "redis://127.0.0.1:6379/0"
os.environ["SMARTBUY_RABBITMQ_URL"] = "amqp://guest:guest@127.0.0.1:5672/"

import pytest
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch
from fastapi import FastAPI

@pytest.fixture(autouse=True)
def mock_redis(request) -> AsyncMock:
    """Mock Redis globally for all tests except Redis manager unit tests."""
    if "test_redis_rabbitmq_managers.py" in request.node.nodeid:
        yield
        return
    with patch("backend.app.core.redis.manager.RedisManager.client", new_callable=PropertyMock) as mock_prop:
        mock_client = AsyncMock()
        mock_client.get.return_value = None
        mock_client.set.return_value = True
        mock_client.delete.return_value = True
        mock_prop.return_value = mock_client
        yield mock_client

# Mock numpy/pandas if missing
try:
    import numpy
except ImportError:
    sys.modules["numpy"] = MagicMock()

try:
    import pandas
except ImportError:
    sys.modules["pandas"] = MagicMock()

# Mock prometheus_client
mock_prometheus = MagicMock()
mock_prometheus.CONTENT_TYPE_LATEST = "text/plain"
mock_prometheus.generate_latest = MagicMock(return_value=b"smartbuy_http_requests_total 1.0")
sys.modules["prometheus_client"] = mock_prometheus

from backend.app.main import create_application
from backend.app.core.config.settings import Settings, get_settings
from backend.app.core.config.environment import Environment


@pytest.fixture
def app() -> FastAPI:
    """FastAPI test application fixture."""
    # Clear settings cache to force reload
    get_settings.cache_clear()
    
    # Remove old temp db file to start clean
    db_file = "test_temp.db"
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except Exception:
            pass

    settings = Settings(
        environment=Environment.TEST,
        startup_connect_external=False,
        database_url="sqlite+aiosqlite:///test_temp.db",
        redis_url="redis://127.0.0.1:6379/0",
        rabbitmq_url="amqp://guest:guest@127.0.0.1:5672/",
    )
    application = create_application(settings)
    
    # Mock JWT authentication globally for integration tests
    from backend.app.api.dependencies import get_current_user_id, get_current_user
    from backend.app.modules.auth.domain.entities import User
    from backend.app.modules.auth.domain.enums import UserRole
    from datetime import datetime, UTC
    from uuid import UUID

    now = datetime.now(UTC)
    mock_test_user = User(
        id=UUID("00000000-0000-0000-0000-000000000001"),
        email="test@smartbuy.local",
        username="testuser",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    application.dependency_overrides[get_current_user_id] = lambda: UUID("00000000-0000-0000-0000-000000000001")
    application.dependency_overrides[get_current_user] = lambda: mock_test_user
    
    # Create all tables in temp SQLite database
    async def create_tables():
        from backend.app.core.database.models import Base
        from backend.app.core.dependency_injection.container import Container
        container = Container(settings)
        engine = container.database_manager.engine
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        await engine.dispose()

    # Execute table creation synchronously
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
        
    return application
