"""Scale-In Engine for managing position size additions."""

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.exceptions import ScalingException


class ScaleInEngine:
    """Governs sizing additions (scaling in) and ensures strict compliance check gating."""

    def __init__(self, allow_losing_additions: bool = False) -> None:
        self.allow_losing_additions = allow_losing_additions

    def validate_scale_in(
        self,
        position: ActivePosition,
        setup_valid: bool,
        risk_approved: bool,
        available_funds: float,
        required_funds: float,
        daily_loss_limit_ok: bool,
        broker_margin_ok: bool,
    ) -> None:
        """Validate if scaling in is allowed. Raises ScalingException if any condition fails."""
        # 1. Profitability check
        is_profitable = position.current_price > position.entry_price
        if not is_profitable and not self.allow_losing_additions:
            raise ScalingException("Cannot scale in: current position is not profitable.")

        # 2. Setup validity
        if not setup_valid:
            raise ScalingException("Cannot scale in: fresh market analysis setup is invalid.")

        # 3. Risk Department approval
        if not risk_approved:
            raise ScalingException("Cannot scale in: Risk Department did not approve increased exposure.")

        # 4. Funds availability
        if available_funds < required_funds:
            raise ScalingException(
                f"Cannot scale in: Insufficient funds ({available_funds} < {required_funds})."
            )

        # 5. Daily loss limits
        if not daily_loss_limit_ok:
            raise ScalingException("Cannot scale in: Daily loss limit is breached or at risk.")

        # 6. Broker margin check
        if not broker_margin_ok:
            raise ScalingException("Cannot scale in: Broker margin checks failed.")
