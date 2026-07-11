"""Stop Loss Engine for validating and adjusting position stop-loss parameters."""

from typing import Optional
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.exceptions import StopLossException


class StopLossEngine:
    """Enforces stop-loss protection rules and validates stop-loss modifications."""

    def __init__(self, allow_loosening: bool = False) -> None:
        self.allow_loosening = allow_loosening

    def validate_modification(self, position: ActivePosition, new_sl: float) -> None:
        """Validate if the stop-loss update is valid.

        Must always exist, and must not loosen unless permitted.
        """
        if new_sl <= 0.0:
            raise StopLossException("Stop-loss must be a positive value.")

        # Check if new stop-loss loosens the protection
        # For a BUY position, loosening means moving the stop-loss lower (i.e. new_sl < current_stop_loss)
        if new_sl < position.current_stop_loss and not self.allow_loosening:
            raise StopLossException(
                f"Cannot loosen stop-loss from {position.current_stop_loss} to {new_sl} under current risk policy."
            )

    def evaluate_breakeven(self, position: ActivePosition) -> tuple[bool, Optional[float]]:
        """Evaluate if the stop-loss should move to breakeven (entry price) once target_1 is achieved."""
        if position.current_price >= position.target_1:
            if position.current_stop_loss < position.entry_price:
                return True, position.entry_price
        return False, None
