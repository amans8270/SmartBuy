"""Regression tests for the opportunity validator's IST window check.

Covers the previously-inverted bug: candidates timestamped in UTC were compared
raw against a 09:00–15:45 window, rejecting most of the real session and
accepting post-close candidates.
"""

from datetime import UTC, datetime

import pytest
from backend.app.modules.trade_opportunity.domain.exceptions import ValidationException
from backend.app.modules.trade_opportunity.validators.opportunity_validator import (
    OpportunityValidator,
)


def _candidate(ts: datetime) -> dict:
    return {
        "instrument": "NIFTY",
        "strategy": "VWAP Bounce",
        "score": 85.0,
        "option": "NIFTY 24500 CE",
        "reason": "test",
        "market_regime": "TRENDING",
        "created_at": ts,
    }


def test_mid_session_utc_candidate_accepted() -> None:
    """11:00 IST Monday = 05:30 UTC — previously REJECTED by the raw comparison."""
    v = OpportunityValidator()
    v.validate(_candidate(datetime(2026, 8, 3, 5, 30, tzinfo=UTC)))


def test_market_open_boundary_accepted() -> None:
    v = OpportunityValidator()
    v.validate(_candidate(datetime(2026, 8, 3, 3, 45, tzinfo=UTC)))  # 09:15 IST Mon


def test_pre_open_rejected() -> None:
    v = OpportunityValidator()
    with pytest.raises(ValidationException):
        v.validate(_candidate(datetime(2026, 8, 3, 3, 44, tzinfo=UTC)))  # 09:14 IST


def test_post_close_rejected() -> None:
    v = OpportunityValidator()
    with pytest.raises(ValidationException):
        v.validate(_candidate(datetime(2026, 8, 3, 10, 1, tzinfo=UTC)))  # 15:31 IST


def test_late_utc_evening_rejected() -> None:
    """14:00 UTC = 19:30 IST — previously ACCEPTED by the raw comparison."""
    v = OpportunityValidator()
    with pytest.raises(ValidationException):
        v.validate(_candidate(datetime(2026, 8, 3, 14, 0, tzinfo=UTC)))


def test_weekend_rejected() -> None:
    v = OpportunityValidator()
    with pytest.raises(ValidationException):
        v.validate(_candidate(datetime(2026, 8, 1, 5, 30, tzinfo=UTC)))  # Saturday


def test_naive_timestamp_interpreted_as_utc() -> None:
    v = OpportunityValidator()
    v.validate(_candidate(datetime(2026, 8, 3, 5, 30)))  # 11:00 IST
