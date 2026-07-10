"""Position sizing engine with strict Indian lot-size enforcement."""

import math


SYMBOL_LOT_SIZES: dict[str, int] = {
    "NIFTY": 50,
    "BANKNIFTY": 25,
    "SENSEX": 10,
}
DEFAULT_LOT_SIZE = 50


class PositionSizer:
    """Calculates position size rounded to lot multiples."""

    def get_lot_size(self, symbol: str) -> int:
        """Return the lot size for a given symbol."""
        upper = symbol.upper()
        # Check longest keys first so BANKNIFTY matches before NIFTY
        for key in sorted(SYMBOL_LOT_SIZES, key=len, reverse=True):
            if key in upper:
                return SYMBOL_LOT_SIZES[key]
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
            return 0, lot_size, True, f"Cannot afford even 1 lot ({lot_size}). Raw qty={raw_quantity:.2f}"

        return final_quantity, lot_size, False, f"Sized to {lot_multiple} lots of {lot_size}"
