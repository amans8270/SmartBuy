"""Position sizing engine with strict Indian lot-size enforcement.

Sizing rule (Elder / Van Tharp): quantity = (equity × risk%) / stop distance,
floored to whole exchange lots. Risk is measured as the planned worst-case
loss at the stop-loss — NOT the full premium value.
"""

import math

# 2025 NSE/BSE F&O lot-size revisions (₹15L minimum contract value regime).
SYMBOL_LOT_SIZES: dict[str, int] = {
    "NIFTY": 75,
    "BANKNIFTY": 30,
    "SENSEX": 20,
}
DEFAULT_LOT_SIZE = 50


class PositionSizer:
    """Calculates position size rounded to lot multiples.

    Lot sizes may be overridden (e.g. from settings) via the constructor;
    they are pure data, so the math is unit-testable deterministically.
    """

    def __init__(self, lot_sizes: dict[str, int] | None = None) -> None:
        self._lot_sizes = dict(SYMBOL_LOT_SIZES)
        if lot_sizes:
            for key, value in lot_sizes.items():
                if isinstance(value, int) and value > 0:
                    self._lot_sizes[key.upper()] = value

    def get_lot_size(self, symbol: str) -> int:
        """Return the lot size for a given symbol."""
        upper = symbol.upper()
        # Check longest keys first so BANKNIFTY matches before NIFTY
        for key in sorted(self._lot_sizes, key=len, reverse=True):
            if key in upper:
                return self._lot_sizes[key]
        return DEFAULT_LOT_SIZE

    def calculate(
        self,
        balance: float,
        risk_pct: float,
        entry_price: float,
        stop_loss: float,
        symbol: str,
    ) -> tuple[int, int, bool, str]:
        """Calculate position size.

        Returns:
            (quantity, lot_size, rejected, message)
        """
        lot_size = self.get_lot_size(symbol)
        max_risk_amount = balance * (risk_pct / 100.0)
        sl_distance = abs(entry_price - stop_loss)

        if sl_distance <= 0:
            return 0, lot_size, True, "Stop loss distance is zero or negative"

        raw_quantity = max_risk_amount / sl_distance
        lot_multiple = math.floor(raw_quantity / lot_size)
        final_quantity = max(0, lot_multiple * lot_size)

        if final_quantity == 0:
            return (
                0,
                lot_size,
                True,
                f"Cannot afford even 1 lot ({lot_size}). Raw qty={raw_quantity:.2f}",
            )

        return final_quantity, lot_size, False, f"Sized to {lot_multiple} lots of {lot_size}"
