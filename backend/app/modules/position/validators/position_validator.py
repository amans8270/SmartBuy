"""Position validator enforcing configuration limits and single active position rules."""

from typing import Optional
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.exceptions import PositionException


class PositionValidator:
    """Enforces boundaries and rules for active option positions."""

    @classmethod
    def validate_new_position(cls, position: ActivePosition, active_exists: bool) -> None:
        """Validate if a new position can be opened.

        Enforces the Single Active Position Rule.
        """
        if active_exists:
            raise PositionException(
                "Single Active Position Rule Violation: Cannot open a new position while another is active."
            )

        if position.quantity <= 0:
            raise PositionException(f"Invalid position quantity: {position.quantity} must be positive.")

        if position.entry_price <= 0.0:
            raise PositionException(f"Invalid entry price: {position.entry_price} must be positive.")

        if position.current_stop_loss >= position.entry_price:
            raise PositionException(
                f"Stop loss {position.current_stop_loss} must be below entry price {position.entry_price}."
            )

        if position.target_1 <= position.entry_price:
            raise PositionException(
                f"Target price {position.target_1} must be above entry price {position.entry_price}."
            )
