"""Time Decay Engine for options premium erosion monitoring."""

from backend.app.modules.position.domain.entities import ActivePosition


class TimeDecayEngine:
    """Monitors premium time decay (Theta) and recommends exit when decay risk is dominant."""

    def __init__(self, max_decay_ratio: float = 0.15, expiry_threshold_days: float = 0.5) -> None:
        self.max_decay_ratio = max_decay_ratio
        self.expiry_threshold_days = expiry_threshold_days

    def evaluate_decay_risk(
        self,
        position: ActivePosition,
        theta: float,  # Daily theta decay (typically negative)
        time_to_expiry_days: float,
    ) -> tuple[bool, str]:
        """Evaluate if the premium decay has become a dominant risk.

        Returns (should_exit, reason).
        """
        if position.current_price <= 0.0:
            return False, ""

        # Daily decay ratio: percentage of option value lost per day due to time decay
        daily_decay_value = abs(theta)
        decay_ratio = daily_decay_value / position.current_price

        # Exit if daily decay eats up too much premium
        if decay_ratio >= self.max_decay_ratio:
            return True, f"High daily time decay: {decay_ratio:.1%} >= {self.max_decay_ratio:.1%}"

        # Exit if option is extremely close to expiry to avoid expiry day wild swings/zeroing
        if time_to_expiry_days <= self.expiry_threshold_days:
            # If position is deep out of the money or just not highly profitable, exit
            if position.pnl_percent < 5.0:
                return True, f"Approaching expiry: {time_to_expiry_days:.2f} days remaining"

        return False, ""
