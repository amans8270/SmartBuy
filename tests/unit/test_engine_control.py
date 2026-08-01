"""Unit tests for EngineControlService."""

from datetime import datetime

import pytest
from backend.app.core.services.engine_control import (
    EngineControlService,
    MarketClosedError,
)


@pytest.mark.asyncio
async def test_engine_control_default_state() -> None:
    service = EngineControlService()
    assert await service.is_started() is False
    status = await service.get_status()
    assert status.is_started is False
    assert status.engine_state == "STOPPED"
    assert status.started_by is None


@pytest.mark.asyncio
async def test_engine_control_start_and_stop(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start/stop mechanics with the market-hours gate relaxed."""
    monkeypatch.setattr(EngineControlService, "is_indian_market_hours", staticmethod(lambda: True))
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


@pytest.mark.asyncio
async def test_engine_start_rejected_when_market_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Outside market hours, start is refused with the next open time."""
    monkeypatch.setattr(EngineControlService, "is_indian_market_hours", staticmethod(lambda: False))
    service = EngineControlService()

    with pytest.raises(MarketClosedError) as exc_info:
        await service.start_engine("test_trader@smartbuy.io")

    assert "market is closed" in str(exc_info.value).lower()
    # next_open_ist must be an ISO timestamp with the +05:30 IST offset
    parsed = datetime.fromisoformat(exc_info.value.next_open_ist)
    assert parsed.utcoffset() is not None
    assert parsed.time().strftime("%H:%M") == "09:15"
    assert parsed.weekday() < 5
    # Engine must remain stopped after rejection
    assert await service.is_started() is False


@pytest.mark.asyncio
async def test_engine_start_gate_disabled_allows_closed_market(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Dev/test escape hatch: require_market_hours=False bypasses the gate."""
    monkeypatch.setattr(EngineControlService, "is_indian_market_hours", staticmethod(lambda: False))
    service = EngineControlService(require_market_hours=False)

    started = await service.start_engine("test_trader@smartbuy.io")
    assert started.is_started is True


@pytest.mark.parametrize(
    ("ist_now", "expected_date"),
    [
        # Monday before open (02:30 UTC = 08:00 IST) -> same Monday 09:15
        (datetime(2026, 8, 3, 2, 30), "2026-08-03"),
        # Monday during hours -> Tuesday
        (datetime(2026, 8, 3, 10, 0), "2026-08-04"),
        # Friday after open -> Monday (skips weekend)
        (datetime(2026, 8, 7, 14, 0), "2026-08-10"),
        # Saturday morning -> Monday
        (datetime(2026, 8, 8, 10, 0), "2026-08-10"),
        # Sunday -> Monday
        (datetime(2026, 8, 9, 12, 0), "2026-08-10"),
    ],
)
def test_next_market_open_ist(ist_now: datetime, expected_date: str) -> None:
    """next_market_open_ist returns the next weekday 09:15 IST.

    Inputs are UTC (naive) timestamps; the shared clock converts to IST.
    """
    from backend.app.shared.utils.market_hours import next_market_open_ist as module_next_open

    parsed = datetime.fromisoformat(module_next_open(ist_now))
    assert parsed.date().isoformat() == expected_date
    assert parsed.time().strftime("%H:%M") == "09:15"
    assert parsed.weekday() < 5
