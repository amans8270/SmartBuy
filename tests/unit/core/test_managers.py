"""Infrastructure manager tests."""

from typing import Any

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.security.secrets import redact_secret


def test_redact_secret() -> None:
    assert redact_secret("abcdef") == "**cdef"
    assert redact_secret(None) == ""
    assert redact_secret("abc") == "***"


async def test_database_manager_close_without_engine() -> None:
    manager = DatabaseManager(Settings(environment=Environment.TEST))

    await manager.close()


async def test_database_manager_session_rolls_back_on_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = DatabaseManager(Settings(environment=Environment.TEST))
    fake_session = FakeSession()

    monkeypatch.setattr(manager, "_session_factory", lambda: fake_session)
    with pytest.raises(RuntimeError):
        async with manager.session():
            raise RuntimeError("boom")

    assert fake_session.rolled_back is True
    assert fake_session.closed is True


async def test_redis_manager_close_without_client() -> None:
    manager = RedisManager(Settings(environment=Environment.TEST))

    await manager.close()


class FakeSession:
    """Fake async database session."""

    def __init__(self) -> None:
        self.rolled_back = False
        self.closed = False

    async def rollback(self) -> None:
        self.rolled_back = True

    async def close(self) -> None:
        self.closed = True

    def __getattr__(self, _: str) -> Any:
        raise AttributeError
