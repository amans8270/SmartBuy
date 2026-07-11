"""Approval Validator — pre-approval condition checks."""

from __future__ import annotations

from datetime import UTC, datetime, time
from uuid import UUID

import structlog

from backend.app.modules.approval.domain.exceptions import InvalidApprovalException

logger = structlog.get_logger(__name__)

# Indian market trading hours (IST = UTC+5:30)
_MARKET_OPEN_IST = time(9, 15)
_MARKET_CLOSE_IST = time(15, 30)
_TRADING_WINDOW_CUTOFF_IST = time(15, 20)


class ApprovalValidator:
    """Validates all pre-conditions before an approval action is allowed.

    Checks performed before granting approval:
    1. Approval session exists and is in PENDING state.
    2. Session has not expired.
    3. Market is currently open (IST trading hours).
    4. Trading window is active (before 15:20 IST — no new entries near close).
    5. No active broker-side position already exists.
    6. Workflow is not locked by a concurrent submission.
    7. Session expiry time has not elapsed.

    Single responsibility: validation only. No mutations, no publishing.
    """

    def __init__(self) -> None:
        pass

    def validate_approve(
        self,
        *,
        session_status: str,
        seconds_remaining: float,
        has_active_position: bool,
        is_locked: bool,
        check_market_hours: bool = True,
    ) -> None:
        """Run all pre-approval checks. Raises InvalidApprovalException on failure.

        Args:
            session_status: Current session status (must be PENDING).
            seconds_remaining: Seconds until session expiry.
            has_active_position: Whether a live position is already open.
            is_locked: Whether the workflow lock is currently held.
            check_market_hours: If True, enforce IST market hours.
        """
        if session_status != "PENDING":
            raise InvalidApprovalException(
                f"Cannot approve a session in status '{session_status}'. "
                "Session must be PENDING."
            )

        if seconds_remaining <= 0:
            raise InvalidApprovalException(
                "Approval session has expired. Cannot approve an expired session."
            )

        if is_locked:
            raise InvalidApprovalException(
                "Workflow is currently locked by a concurrent submission. "
                "Please wait and retry."
            )

        if has_active_position:
            raise InvalidApprovalException(
                "A position is already active. The Single Trade Rule prevents "
                "opening a new trade while a position is open."
            )

        if check_market_hours:
            self._check_market_hours()

    def validate_reject(
        self,
        *,
        session_status: str,
        reason: str,
    ) -> None:
        """Validate a rejection request. Raises InvalidApprovalException on failure.

        Args:
            session_status: Current status (must be PENDING).
            reason: Non-empty rejection reason.
        """
        if session_status != "PENDING":
            raise InvalidApprovalException(
                f"Cannot reject a session in status '{session_status}'. "
                "Session must be PENDING."
            )

        if not reason or not reason.strip():
            raise InvalidApprovalException("Rejection reason must not be empty.")

    # ------------------------------------------------------------------
    # Market hours
    # ------------------------------------------------------------------

    def _check_market_hours(self) -> None:
        """Enforce IST market open/trading window hours."""
        from datetime import timezone, timedelta
        IST = timezone(timedelta(hours=5, minutes=30))
        now_ist = datetime.now(IST).time()

        if now_ist < _MARKET_OPEN_IST:
            raise InvalidApprovalException(
                f"Market is not yet open. Opens at {_MARKET_OPEN_IST.strftime('%H:%M')} IST. "
                f"Current IST time: {now_ist.strftime('%H:%M')}"
            )

        if now_ist >= _MARKET_CLOSE_IST:
            raise InvalidApprovalException(
                f"Market is closed. Closed at {_MARKET_CLOSE_IST.strftime('%H:%M')} IST. "
                f"Current IST time: {now_ist.strftime('%H:%M')}"
            )

        if now_ist >= _TRADING_WINDOW_CUTOFF_IST:
            raise InvalidApprovalException(
                f"Trading window has closed for new entries "
                f"(cutoff: {_TRADING_WINDOW_CUTOFF_IST.strftime('%H:%M')} IST). "
                f"Current IST time: {now_ist.strftime('%H:%M')}"
            )

    def is_market_open(self) -> bool:
        """Return True if the Indian market is currently open."""
        from datetime import timezone, timedelta
        IST = timezone(timedelta(hours=5, minutes=30))
        now_ist = datetime.now(IST).time()
        return _MARKET_OPEN_IST <= now_ist < _MARKET_CLOSE_IST

    def is_trading_window_active(self) -> bool:
        """Return True if new trade entries are allowed (before 15:20 IST cutoff)."""
        from datetime import timezone, timedelta
        IST = timezone(timedelta(hours=5, minutes=30))
        now_ist = datetime.now(IST).time()
        return _MARKET_OPEN_IST <= now_ist < _TRADING_WINDOW_CUTOFF_IST
