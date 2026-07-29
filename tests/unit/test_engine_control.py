"""Unit tests for EngineControlService."""

import pytest
from backend.app.core.services.engine_control import EngineControlService


@pytest.mark.asyncio
async def test_engine_control_default_state() -> None:
    service = EngineControlService()
    assert await service.is_started() is False
    status = await service.get_status()
    assert status.is_started is False
    assert status.engine_state == "STOPPED"
    assert status.started_by is None


@pytest.mark.asyncio
async def test_engine_control_start_and_stop() -> None:
    service = EngineControlService()

    started = await service.start_engine("test_trader@smartbuy.io")
    assert started.is_started is True
    assert started.engine_state == "RUNNING"
    assert started.started_by == "test_trader@smartbuy.io"
    assert started.started_at is not None
    assert await service.is_started() is True

    stopped = await service.stop_engine()
    assert stopped.is_started is False
    assert stopped.engine_state == "STOPPED"
    assert stopped.started_by is None
    assert await service.is_started() is False
