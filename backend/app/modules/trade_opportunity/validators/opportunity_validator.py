"""Opportunity Validator."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from backend.app.modules.trade_opportunity.domain.exceptions import ValidationException
from backend.app.shared.utils.market_hours import (
    IST,
    MARKET_CLOSE_TIME,
    MARKET_OPEN_TIME,
)


class OpportunityValidator:
    """Validates structural fields, active indices, scoring limits, and trading hour windows."""

    def __init__(self, enforce_trading_window: bool = True) -> None:
        # True in production; disabled only for deterministic offline testing.
        self._enforce_window = enforce_trading_window

    def validate(self, candidate: dict[str, Any]) -> None:
        """Check integrity of the parsed trade opportunity candidate."""
        # 1. Instrument check
        instrument = candidate.get("instrument", "")
        if not instrument or instrument.upper() not in ["NIFTY", "BANKNIFTY", "SENSEX"]:
            raise ValidationException(f"Unsupported instrument: {instrument}")

        # 2. Strategy check
        strategy = candidate.get("strategy", "")
        if not strategy or not strategy.strip():
            raise ValidationException("Opportunity strategy cannot be empty")

        # 3. Score range
        score = candidate.get("score", 0.0)
        if not (0.0 <= score <= 100.0):
            raise ValidationException(f"Opportunity score ({score}) must be between 0 and 100")

        # 4. Required fields check
        for field in ["option", "reason", "market_regime"]:
            if not candidate.get(field):
                raise ValidationException(f"Missing required opportunity field: {field}")

        # 5. Trading window check — standard NSE hours, 09:15 to 15:30 IST.
        # The candidate's timestamp (produced in UTC by the coordinator) is
        # converted to IST before comparison. Previously this compared the raw
        # UTC wall time against a 09:00–15:45 window, which rejected most of
        # the real session and accepted post-close candidates.
        ts = candidate.get("created_at")
        if self._enforce_window and isinstance(ts, datetime):
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=ZoneInfo("UTC"))
            ist_time = ts.astimezone(IST)
            if ist_time.weekday() >= 5 or not (
                MARKET_OPEN_TIME <= ist_time.time() <= MARKET_CLOSE_TIME
            ):
                raise ValidationException(
                    f"Opportunity created outside trading window hours "
                    f"(09:15-15:30 IST): {ist_time.strftime('%H:%M IST, %A')}"
                )

        # 6. Bid-Ask spread liquidity check (max 1.5% of LTP)
        bid = candidate.get("bid", 0.0) or 0.0
        ask = candidate.get("ask", 0.0) or 0.0
        if bid > 0 and ask > 0 and ask >= bid:
            spread_pct = (ask - bid) / ask
            if spread_pct > 0.015:
                raise ValidationException(
                    f"Option bid-ask spread ({spread_pct * 100:.2f}%) "
                    "exceeds max 1.5% liquidity threshold"
                )
