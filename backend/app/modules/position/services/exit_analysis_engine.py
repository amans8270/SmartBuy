"""Exit Analysis Engine for evaluating active trade closure conditions."""

from enum import StrEnum
from typing import Optional
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import ExitReason


class ExitSignal(StrEnum):
    HOLD = "HOLD"
    MOVE_STOPLOSS = "MOVE_STOPLOSS"
    EXIT = "EXIT"


class ExitAnalysisEngine:
    """Evaluates various exit conditions (stop-loss, target, time decay, manual) and outputs action recommendations."""

    def evaluate(
        self,
        position: ActivePosition,
        current_time: str,  # format "HH:MM" in Indian market hours (IST)
        manual_exit_requested: bool = False,
        trend_reversal: bool = False,
        regime_deteriorated: bool = False,
        option_decay_exit: bool = False,
        option_liquidity_exit: bool = False,
    ) -> tuple[ExitSignal, Optional[ExitReason], str]:
        """Perform evaluation of exit rules for the active position."""
        # 1. Manual Exit
        if manual_exit_requested:
            return ExitSignal.EXIT, ExitReason.MANUAL, "Manual exit requested by trader."

        # 2. Stop Loss
        if position.current_price <= position.current_stop_loss:
            return ExitSignal.EXIT, ExitReason.STOP_LOSS, f"Stop-loss hit at {position.current_price} <= {position.current_stop_loss}."

        # 3. Target Reached
        if position.target_2 is not None and position.current_price >= position.target_2:
            return ExitSignal.EXIT, ExitReason.TARGET_REACHED, f"Target 2 hit at {position.current_price} >= {position.target_2}."

        # 4. Market Closing check (IST 15:20)
        # Assuming format is "HH:MM" e.g., "15:20"
        try:
            hour, minute = map(int, current_time.split(":"))
            if (hour == 15 and minute >= 20) or hour > 15:
                return ExitSignal.EXIT, ExitReason.TIME_BASED_EXIT, f"Market closing soon: current time is {current_time} IST."
        except Exception:
            pass

        # 5. Volatility / Liquidity Collapse from option behaviour
        if option_liquidity_exit:
            return ExitSignal.EXIT, ExitReason.LIQUIDITY_COLLAPSE, "Option bid-ask spread widened beyond limit."

        # 6. Time Decay
        if option_decay_exit:
            return ExitSignal.EXIT, ExitReason.TIME_DECAY, "Option premium erosion exceeds acceptable levels."

        # 7. Trend Reversal
        if trend_reversal:
            return ExitSignal.EXIT, ExitReason.TREND_REVERSAL, "Underlying indicator trend reversal detected."

        # 8. Regime Deterioration
        if regime_deteriorated:
            return ExitSignal.EXIT, ExitReason.REGIME_SHIFT, "Market regime shifted to unfavourable state."

        # 9. Default Hold
        return ExitSignal.HOLD, None, "Maintain position."
