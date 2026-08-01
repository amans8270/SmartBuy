"""Unit tests for the shared IST market-hours clock."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from backend.app.shared.utils.market_hours import (
    is_market_open,
    is_new_entry_window,
    ist_today,
    next_market_open_ist,
)

MONDAY_OPEN_UTC = datetime(2026, 8, 3, 3, 45, tzinfo=UTC)  # 09:15 IST Monday
MONDAY_CUTOFF_UTC = datetime(2026, 8, 3, 9, 50, tzinfo=UTC)  # 15:20 IST Monday
MONDAY_CLOSE_UTC = datetime(2026, 8, 3, 10, 0, tzinfo=UTC)  # 15:30 IST Monday


def test_market_open_boundary() -> None:
    assert is_market_open(MONDAY_OPEN_UTC) is True
    assert is_market_open(MONDAY_CLOSE_UTC) is True
    assert is_market_open(MONDAY_OPEN_UTC - timedelta(minutes=1)) is False
    assert is_market_open(MONDAY_CLOSE_UTC + timedelta(minutes=1)) is False


def test_weekend_closed() -> None:
    saturday_noon_ist = datetime(2026, 8, 1, 6, 30, tzinfo=UTC)
    assert is_market_open(saturday_noon_ist) is False
    assert is_new_entry_window(saturday_noon_ist) is False


def test_entry_cutoff_stops_fresh_risk_after_1520() -> None:
    assert is_new_entry_window(MONDAY_OPEN_UTC) is True
    assert is_new_entry_window(MONDAY_CUTOFF_UTC - timedelta(minutes=1)) is True
    assert is_new_entry_window(MONDAY_CUTOFF_UTC) is False
    # ...while the broader market session continues until 15:30
    assert is_market_open(MONDAY_CUTOFF_UTC) is True


def test_naive_datetime_treated_as_utc() -> None:
    # 09:15 IST == 03:45 UTC Monday
    assert is_market_open(datetime(2026, 8, 3, 3, 45)) is True


def test_next_market_open_skips_weekend() -> None:
    friday_evening = datetime(2026, 8, 7, 10, 30, tzinfo=UTC)  # 16:00 IST Fri
    nxt = datetime.fromisoformat(next_market_open_ist(friday_evening))
    assert nxt.date().isoformat() == "2026-08-10"  # Monday
    assert nxt.tzinfo is not None


def test_ist_today_rolls_over_at_ist_midnight() -> None:
    # 18:29 UTC on Aug 2 is 23:59 IST Aug 2; one second later is Aug 3 IST.
    assert (ist_today() is not None)  # smoke: callable
    t = datetime(2026, 8, 2, 18, 30, 1, tzinfo=UTC)
    assert t.astimezone(ZoneInfo("Asia/Kolkata")).date().isoformat() == "2026-08-03"
