"""Exit condition evaluator for active positions."""

from datetime import datetime, timezone, timedelta
from typing import Optional

import structlog

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import ExitReason

logger = structlog.get_logger(__name__)

# IST = UTC + 5:30
IST = timezone(timedelta(hours=5, minutes=30))
# Force exit time: 15:20 IST
FORCE_EXIT_HOUR = 15
FORCE_EXIT_MINUTE = 20


class ExitManager:
    """Evaluates all exit conditions for an active position."""

    def evaluate_exit(
        self, position: ActivePosition, current_time: datetime
    ) -> tuple[bool, Optional[ExitReason]]:
        """Check all exit conditions.

        Returns:
            (should_exit, reason) — if should_exit is True, reason is set.
        """
        # 1. Stop Loss Hit (for option buying / long positions)
        if position.current_price <= position.current_stop_loss:
            logger.info(
                "exit_stop_loss",
                position_id=str(position.position_id),
                current_price=position.current_price,
                stop_loss=position.current_stop_loss,
            )
            return True, ExitReason.STOP_LOSS

        # 2. Target 2 Hit
        if position.target_2 is not None and position.current_price >= position.target_2:
            logger.info(
                "exit_target_2",
                position_id=str(position.position_id),
                current_price=position.current_price,
                target_2=position.target_2,
            )
            return True, ExitReason.TARGET_2

        # 3. Time-Based Exit (CRITICAL for Indian Options)
        # Force exit at 15:20 IST to avoid end-of-day decay/slippage
        ist_time = current_time.astimezone(IST)
        if (
            ist_time.hour > FORCE_EXIT_HOUR
            or (ist_time.hour == FORCE_EXIT_HOUR and ist_time.minute >= FORCE_EXIT_MINUTE)
        ):
            logger.info(
                "exit_time_based",
                position_id=str(position.position_id),
                ist_time=ist_time.strftime("%H:%M:%S"),
            )
            return True, ExitReason.TIME_BASED_EXIT

        return False, None
