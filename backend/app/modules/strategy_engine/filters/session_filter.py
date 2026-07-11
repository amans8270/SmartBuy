"""Session Filter for Strategy eligibility."""

from typing import List, Tuple
from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.domain.enums import TradingSession


class SessionFilter:
    """Filters strategies based on allowed trading hours and session types (Opening, Morning, Mid, Lunch, Afternoon, Closing, Expiry)."""

    def is_eligible(self, strategy: Strategy, current_session: TradingSession, is_expiry_day: bool) -> Tuple[bool, str]:
        """Check if the strategy can run during the active market session."""
        if not strategy.allowed_sessions:
            # If no sessions are configured, it is unrestricted
            return True, "No session restrictions"

        # Expiry check: if today is expiry and strategy allows Expiry Session
        if is_expiry_day and TradingSession.EXPIRY_SESSION in strategy.allowed_sessions:
            return True, "Expiry session allowed"

        if current_session in strategy.allowed_sessions:
            return True, f"Session {current_session} is allowed"

        return False, f"Session {current_session} not allowed for strategy (allowed: {strategy.allowed_sessions})"
