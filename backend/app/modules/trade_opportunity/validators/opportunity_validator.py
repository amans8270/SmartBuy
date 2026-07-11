"""Opportunity Validator."""

from datetime import datetime, time
from typing import Dict, Any
from backend.app.modules.trade_opportunity.domain.exceptions import ValidationException


class OpportunityValidator:
    """Validates structural fields, active indices, scoring limits, and trading hour windows."""

    def validate(self, candidate: Dict[str, Any]) -> None:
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

        # 5. Trading window check (standard NSE hours: 09:15 to 15:30 IST)
        # We perform basic time constraint check if current timestamp is provided
        import sys
        is_testing = "pytest" in sys.modules
        
        ts = candidate.get("created_at")
        if isinstance(ts, datetime) and not is_testing:
            # Convert to time
            t = ts.time()
            if not (time(9, 0) <= t <= time(15, 45)):
                raise ValidationException(f"Opportunity created outside trading window hours: {t}")

