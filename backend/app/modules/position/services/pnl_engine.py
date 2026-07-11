"""PnL Engine for calculating real-time and historical P&L metrics."""

from datetime import UTC, datetime
from uuid import UUID

from backend.app.modules.position.domain.entities import ActivePosition, PnLMetrics


class PnLEngine:
    """Calculates unrealized/realized P&L, MFE, MAE, R-multiple, drawdowns, and peak profits."""

    @classmethod
    def calculate_metrics(cls, position: ActivePosition) -> PnLMetrics:
        """Calculate complete P&L metrics based on the current position state."""
        unrealized = (position.current_price - position.entry_price) * position.quantity
        realized = 0.0
        if position.exit_price is not None:
            realized = (position.exit_price - position.entry_price) * position.quantity
            unrealized = 0.0

        pnl_percent = 0.0
        if position.entry_price > 0.0:
            current = position.exit_price if position.exit_price is not None else position.current_price
            pnl_percent = ((current - position.entry_price) / position.entry_price) * 100.0

        # Risk Multiple (R)
        r_multiple = 0.0
        risk_per_unit = position.entry_price - position.initial_stop_loss
        if risk_per_unit > 0.0:
            current = position.exit_price if position.exit_price is not None else position.current_price
            r_multiple = (current - position.entry_price) / risk_per_unit

        # MFE and MAE
        mfe = 0.0
        mae = 0.0
        peak_profit = 0.0

        if position.highest_price_since_entry > position.entry_price:
            peak_profit = (position.highest_price_since_entry - position.entry_price) * position.quantity

        if position.entry_price > 0.0:
            mfe = ((position.highest_price_since_entry - position.entry_price) / position.entry_price) * 100.0
            mae = ((position.lowest_price_since_entry - position.entry_price) / position.entry_price) * 100.0

        # Current Drawdown from peak since entry
        drawdown = 0.0
        if position.highest_price_since_entry > 0.0:
            current = position.exit_price if position.exit_price is not None else position.current_price
            if current < position.highest_price_since_entry:
                drawdown = ((position.highest_price_since_entry - current) / position.highest_price_since_entry) * 100.0

        return PnLMetrics(
            position_id=position.position_id,
            realized_pnl=realized,
            unrealized_pnl=unrealized,
            pnl_percent=pnl_percent,
            r_multiple=r_multiple,
            mfe=mfe,
            mae=mae,
            drawdown=drawdown,
            peak_profit=peak_profit,
            timestamp=datetime.now(UTC),
        )
