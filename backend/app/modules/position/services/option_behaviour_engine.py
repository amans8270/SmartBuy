"""Option Behaviour Engine for monitoring Greeks, IV, and liquidity metrics."""

from typing import Any
from backend.app.modules.position.domain.entities import ActivePosition


class OptionBehaviourEngine:
    """Monitors Greeks (Delta, Gamma, Vega), IV, OI, and bid-ask spreads to evaluate option behaviour."""

    def __init__(self, max_spread_pct: float = 0.10) -> None:
        self.max_spread_pct = max_spread_pct

    def generate_observations(
        self,
        position: ActivePosition,
        delta: float,
        gamma: float,
        theta: float,
        vega: float,
        iv: float,
        oi: float,
        bid: float,
        ask: float,
        initial_iv: float,
    ) -> dict[str, Any]:
        """Generate structured observations for the Exit Analysis Engine."""
        spread = ask - bid
        mid = (bid + ask) / 2.0
        spread_pct = (spread / mid) if mid > 0.0 else 0.0

        # Liquidity collapse check
        liquidity_risk = spread_pct > self.max_spread_pct

        # IV collapse check (negative for option buyers)
        iv_change = iv - initial_iv
        iv_collapse = iv_change < -15.0  # Volatility crush (e.g. drop of 15% IV)

        # Delta decay check (if Delta gets too small for a long call/put, it won't move with underlying)
        delta_decay = abs(delta) < 0.15

        should_exit = False
        reason = ""

        if liquidity_risk:
            should_exit = True
            reason = f"Liquidity collapse: bid/ask spread {spread_pct:.1%} exceeds threshold {self.max_spread_pct:.1%}"
        elif iv_collapse:
            should_exit = True
            reason = f"Volatility crush: IV dropped from {initial_iv}% to {iv}%"
        elif delta_decay:
            should_exit = True
            reason = f"Delta decay: option delta {abs(delta):.2f} dropped below 0.15"

        return {
            "delta": delta,
            "gamma": gamma,
            "theta": theta,
            "vega": vega,
            "iv": iv,
            "oi": oi,
            "spread_pct": spread_pct,
            "liquidity_risk": liquidity_risk,
            "iv_collapse": iv_collapse,
            "delta_decay": delta_decay,
            "should_exit": should_exit,
            "reason": reason,
        }
