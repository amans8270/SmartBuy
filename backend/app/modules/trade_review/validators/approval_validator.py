"""Approval validator enforcing all gate conditions before trade authorization."""

from __future__ import annotations

from datetime import UTC, datetime, time, timezone, timedelta
from uuid import UUID

import structlog

from backend.app.modules.trade_review.domain.exceptions import ApprovalException

from backend.app.core.config.settings import Settings

logger = structlog.get_logger(__name__)

# Indian market trading hours (IST = UTC+5:30)
_MARKET_OPEN_IST = time(9, 15)
_MARKET_CLOSE_IST = time(15, 30)
_TRADING_WINDOW_CUTOFF_IST = time(15, 20)


class ApprovalValidator:
    """Enforces all manual approval pre-conditions before allowing trade authorization."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings

    def validate_action(
        self,
        *,
        session_status: str,
        seconds_remaining: float,
        has_active_position: bool,
        is_locked: bool,
        broker_connected: bool,
        check_market_hours: bool = True,
    ) -> None:
        """Run all manual approval pre-conditions. Raises ApprovalException on failure."""
        if session_status != "PENDING":
            raise ApprovalException(
                f"Cannot authorize review session in status '{session_status}'. Session must be PENDING."
            )

        if seconds_remaining <= 0:
            raise ApprovalException("Review session has expired. Action not allowed.")

        if is_locked:
            raise ApprovalException("Workflow is currently locked by a concurrent action.")

        if has_active_position:
            raise ApprovalException(
                "Cannot approve trade: A position is already active. "
                "The Single Trade Rule prevents concurrent trades."
            )

        if not broker_connected:
            raise ApprovalException("Broker execution interface is disconnected.")

        is_test_env = self._settings is not None and str(getattr(self._settings, "environment", "")).lower() == "test"
        require_hours = (self._settings.engine_require_market_hours if self._settings else True) and not is_test_env

        if check_market_hours and require_hours:
            self._check_market_hours()

    def _check_market_hours(self) -> None:
        IST = timezone(timedelta(hours=5, minutes=30))
        now_ist = datetime.now(IST).time()

        if now_ist < _MARKET_OPEN_IST:
            raise ApprovalException(
                f"Market is closed. Opens at {_MARKET_OPEN_IST.strftime('%H:%M')} IST. "
                f"Current IST time: {now_ist.strftime('%H:%M')}"
            )

        if now_ist >= _MARKET_CLOSE_IST:
            raise ApprovalException(
                f"Market is closed. Closed at {_MARKET_CLOSE_IST.strftime('%H:%M')} IST. "
                f"Current IST time: {now_ist.strftime('%H:%M')}"
            )

        if now_ist >= _TRADING_WINDOW_CUTOFF_IST:
            raise ApprovalException(
                f"Trading window has closed (cutoff: {_TRADING_WINDOW_CUTOFF_IST.strftime('%H:%M')} IST). "
                f"Current IST time: {now_ist.strftime('%H:%M')}"
            )
