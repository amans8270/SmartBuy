"""Stop-loss trailing logic."""

from typing import Optional

import structlog

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import PositionStatus

logger = structlog.get_logger(__name__)


class StopLossManager:
    """Deterministic, rule-based trailing stop-loss manager."""

    def evaluate_tick(self, position: ActivePosition) -> tuple[bool, Optional[float], Optional[float]]:
        """Evaluate whether the stop loss should be trailed.

        Returns:
            (sl_moved, old_sl, new_sl) — if sl_moved is True, old_sl and new_sl are set.
        """
        # Rule: If price hits Target 1, move SL to entry price (breakeven)
        if (
            position.current_price >= position.target_1
            and position.current_stop_loss < position.entry_price
            and position.status == PositionStatus.OPENED
        ):
            old_sl = position.current_stop_loss
            new_sl = position.entry_price
            position.current_stop_loss = new_sl
            position.status = PositionStatus.TRAILING
            logger.info(
                "sl_moved_to_breakeven",
                position_id=str(position.position_id),
                old_sl=old_sl,
                new_sl=new_sl,
            )
            return True, old_sl, new_sl

        return False, None, None
