"""Trailing Stop Engine for adaptive stop-loss calculations."""

from typing import Optional, Tuple
from backend.app.modules.position.domain.entities import ActivePosition


class TrailingStopEngine:
    """Implements adaptive trailing stop-loss logic based on ATR, volatility, and trend strength."""

    def __init__(
        self,
        default_multiplier: float = 2.0,
        tighten_on_high_trend: bool = True,
        tighten_on_decay: bool = True,
    ) -> None:
        self.default_multiplier = default_multiplier
        self.tighten_on_high_trend = tighten_on_high_trend
        self.tighten_on_decay = tighten_on_decay

    def calculate_1_75_trailing_stop(
        self,
        position: ActivePosition,
        atr: float = 0.5,
        ema9: float = 0.0,
    ) -> Tuple[bool, float, str]:
        """Calculate trailing stop with mandatory +1.75% return gain lock.

        Returns (should_move, new_stop_loss, reason).
        """
        if position.entry_price <= 0.0:
            return False, position.current_stop_loss, ""

        pnl_pct = ((position.current_price - position.entry_price) / position.entry_price) * 100.0

        # Check if position hit +1.75% return threshold
        if pnl_pct >= 1.75:
            # Baseline minimum gain lock at +1.75%
            base_locked_sl = position.entry_price * 1.0175

            # Dynamic ATR (1.5x) trailing stop from highest price reached
            atr_sl = position.highest_price_since_entry - (1.5 * max(0.1, atr))

            # Dynamic EMA 9 floor
            target_sl = max(base_locked_sl, atr_sl, ema9)

            if target_sl > position.current_stop_loss:
                return True, round(target_sl, 2), "LOCKED_1_75_PCT_AND_TRAILING"

        return False, position.current_stop_loss, ""

    def calculate_trailing_stop(
        self,
        position: ActivePosition,
        atr: float,
        volatility: float,
        trend_strength: float,  # e.g. ADX value, 0 to 100
        time_to_expiry_days: float,  # Days remaining to option expiry
    ) -> tuple[bool, float]:
        """Calculate trailing stop-loss. Returns (should_move, new_stop_loss)."""
        # Determine base multiplier
        multiplier = self.default_multiplier

        # If trend is extremely strong (e.g. ADX > 40), we tighten the stop-loss to lock in gains
        if self.tighten_on_high_trend and trend_strength > 40.0:
            multiplier = max(1.0, multiplier * 0.75)

        # If option is close to expiry (e.g. less than 2 days remaining), we tighten to protect against decay
        if self.tighten_on_decay and time_to_expiry_days < 2.0:
            multiplier = max(1.0, multiplier * 0.6)

        # Volatility scaling: if volatility is very high, we might want to widen slightly to prevent stop-out
        if volatility > 50.0:
            multiplier = multiplier * 1.2

        # Trailing stop price = Highest observed price - (ATR * multiplier)
        calculated_sl = position.highest_price_since_entry - (atr * multiplier)

        # Enforce that stop-loss can only be moved higher (tighter)
        if calculated_sl > position.current_stop_loss:
            return True, calculated_sl

        return False, position.current_stop_loss
