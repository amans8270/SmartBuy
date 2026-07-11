"""Order validator enforcing gate conditions before broker order submission."""

from __future__ import annotations

from datetime import datetime, time, timezone, timedelta
import structlog

from backend.app.modules.execution.domain.exceptions import ExecutionException

logger = structlog.get_logger(__name__)

# Indian market trading hours (IST = UTC+5:30)
_MARKET_OPEN_IST = time(9, 15)
_MARKET_CLOSE_IST = time(15, 30)


class OrderValidator:
    """Validates order details, market conditions, and fund availability before execution routing."""

    def __init__(self) -> None:
        pass

    def validate_order(
        self,
        *,
        symbol: str,
        quantity: int,
        price: float | None,
        trigger_price: float | None,
        available_funds: float,
        has_active_position: bool,
        broker_connected: bool,
        check_market_hours: bool = True,
    ) -> None:
        """Enforces all gate validations. Raises ExecutionException if any validation fails."""
        if not symbol or not symbol.strip():
            raise ExecutionException("Order validation failed: Instrument symbol is empty.")

        if quantity <= 0:
            raise ExecutionException(f"Order validation failed: Invalid quantity {quantity}.")

        if has_active_position:
            raise ExecutionException(
                "Order validation failed: Single Active Position Rule violated. A position is already open."
            )

        if not broker_connected:
            raise ExecutionException("Order validation failed: Broker execution interface is disconnected.")

        # Estimate capital required
        price_val = price or trigger_price or 1.0
        capital_required = price_val * quantity
        if available_funds < capital_required:
            raise ExecutionException(
                f"Order validation failed: Insufficient funds. Required: {capital_required}, Available: {available_funds}."
            )

        if check_market_hours:
            self._check_market_hours()

    def _check_market_hours(self) -> None:
        IST = timezone(timedelta(hours=5, minutes=30))
        now_ist = datetime.now(IST).time()

        if now_ist < _MARKET_OPEN_IST or now_ist >= _MARKET_CLOSE_IST:
            raise ExecutionException(
                f"Order validation failed: Market is closed (Trading hours: {_MARKET_OPEN_IST.strftime('%H:%M')} to "
                f"{_MARKET_CLOSE_IST.strftime('%H:%M')} IST). Current IST time: {now_ist.strftime('%H:%M')}."
            )
