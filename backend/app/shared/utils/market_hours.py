"""Single source of truth for Indian market hours (NSE).

Every module that needs "is the market open" or "what day is it in IST"
MUST use this module. Historically the codebase had seven call sites with
four different timezone techniques and three different window definitions —
including one inverted UTC-vs-IST check. India Standard Time has no DST, so
a zoneinfo clock is correct year-round.
"""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

MARKET_OPEN_TIME = time(9, 15)
MARKET_CLOSE_TIME = time(15, 30)
# No fresh risk after this point; matches approval/trade-review validators
# and the 15:20 mandatory intraday square-off.
ENTRY_CUTOFF_TIME = time(15, 20)

MARKET_HOURS_LABEL = "09:15-15:30 IST, Mon-Fri"


def now_ist() -> datetime:
    """Current IST wall-clock time (timezone-aware)."""
    return datetime.now(IST)


def ist_today() -> date:
    """Today's date as seen from IST (drives daily-loss / settlement keys)."""
    return now_ist().date()


def _as_ist(now: datetime | None) -> datetime:
    if now is None:
        return now_ist()
    if now.tzinfo is None:
        # Naive datetimes are treated as UTC before conversion to IST.
        return now.replace(tzinfo=ZoneInfo("UTC")).astimezone(IST)
    return now.astimezone(IST)


def is_market_open(now: datetime | None = None) -> bool:
    """True within 09:15–15:30 IST, Monday–Friday (no holiday calendar yet)."""
    t = _as_ist(now)
    if t.weekday() >= 5:  # Sat=5, Sun=6
        return False
    return MARKET_OPEN_TIME <= t.time() <= MARKET_CLOSE_TIME


def is_new_entry_window(now: datetime | None = None) -> bool:
    """True when *fresh risk* may be initiated: 09:15–15:20 IST, Mon–Fri."""
    t = _as_ist(now)
    if t.weekday() >= 5:
        return False
    return MARKET_OPEN_TIME <= t.time() < ENTRY_CUTOFF_TIME


def is_within_entry_cutoff_window(candidate_ist_time: time) -> bool:
    """Pure helper for validators comparing a pre-converted IST time."""
    return MARKET_OPEN_TIME <= candidate_ist_time < ENTRY_CUTOFF_TIME


def next_market_open_ist(from_now: datetime | None = None) -> str:
    """ISO timestamp (with +05:30 offset) of the next market open."""
    t = _as_ist(from_now)
    candidate_date = t.date()
    if t.time() >= MARKET_OPEN_TIME:
        candidate_date = candidate_date + timedelta(days=1)
    while candidate_date.weekday() >= 5:
        candidate_date = candidate_date + timedelta(days=1)
    next_open = datetime.combine(candidate_date, MARKET_OPEN_TIME, tzinfo=IST)
    return next_open.isoformat()
