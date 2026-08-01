"""Paper broker connection simulating standard Indian broker execution."""

import asyncio
import random
from uuid import uuid4

import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.broker.connections.base import BrokerConnection
from backend.app.modules.broker.domain.entities import (
    BrokerOrder,
    FundsResponse,
    OrderResponse,
    OrderStatus,
)
from backend.app.modules.paper_trading.domain.entities import PaperFill
from backend.app.modules.paper_trading.repositories.paper_repository import PaperRepository
from backend.app.modules.paper_trading.services.indian_cost_model import (
    indian_option_round_trip_cost,
)
from backend.app.modules.paper_trading.services.paper_account_manager import PaperAccountManager
from backend.app.modules.position.repositories.position_repository import PositionRepository

from backend.app.core.config.settings import Settings
from backend.app.shared.utils.market_hours import is_market_open

logger = structlog.get_logger(__name__)

FLAT_BROKERAGE_FEE = 20.0  # ₹20 flat fee per executed order


class PaperBrokerConnection(BrokerConnection):
    """Simulated broker connection using Redis LTP and local margin rules."""

    def __init__(
        self,
        redis_manager: RedisManager,
        paper_repository: PaperRepository,
        paper_account_manager: PaperAccountManager,
        position_repository: PositionRepository,
        settings: Settings | None = None,
    ) -> None:
        self._redis_manager = redis_manager
        self._repository = paper_repository
        self._account_manager = paper_account_manager
        self._position_repository = position_repository
        self._settings = settings
        self._orders: dict[str, OrderStatus] = {}

    async def place_order(
        self,
        order: BrokerOrder,
        check_market_hours: bool = True,
    ) -> OrderResponse:
        """Submit a paper trade order with simulated slippage and brokerage."""
        broker_order_id = f"PAPER-{uuid4().hex[:8].upper()}"
        symbol = order.symbol
        direction = order.direction.value if hasattr(order.direction, "value") else str(order.direction)
        order_type = order.order_type.value if hasattr(order.order_type, "value") else str(order.order_type)

        is_test_env = self._settings is not None and str(getattr(self._settings, "environment", "")).lower() == "test"
        require_hours = (self._settings.engine_require_market_hours if self._settings else True) and not is_test_env

        if check_market_hours and require_hours and not is_market_open():
            logger.warning("paper_order_rejected_market_closed", symbol=symbol)
            self._orders[broker_order_id] = OrderStatus.REJECTED
            return OrderResponse(
                broker_order_id=broker_order_id,
                status=OrderStatus.REJECTED,
                message="Indian market is closed. Paper trades execute only during live market hours (09:15-15:30 IST).",
            )

        logger.info(
            "paper_order_placed",
            broker_order_id=broker_order_id,
            symbol=symbol,
            direction=direction,
            quantity=order.quantity,
        )

        # 1. Fetch current LTP from Redis (fallback to order price or 150.0)
        redis_client = self._redis_manager.client
        ltp_raw = await redis_client.get(f"market_data:ltp:{symbol.upper()}")
        ltp = float(ltp_raw) if ltp_raw else (order.price or 150.0)

        # 2. Calculate Slippage
        # Indian options buying slippage (0.05 to 0.15 points for NIFTY)
        slippage = round(random.uniform(0.05, 0.15), 2)
        if direction == "BUY":
            simulated_fill_price = ltp + slippage
        else:
            simulated_fill_price = ltp - slippage

        # 3. Margin check for BUY orders
        if direction == "BUY":
            required_margin = ltp * order.quantity
            allocated = await self._account_manager.allocate_margin(required_margin)
            if not allocated:
                self._orders[broker_order_id] = OrderStatus.REJECTED
                return OrderResponse(
                    broker_order_id=broker_order_id,
                    status=OrderStatus.REJECTED,
                    message=f"Insufficient paper margin. Required: {required_margin:.2f}",
                )

        # 4. Brokerage flat fee
        brokerage = FLAT_BROKERAGE_FEE

        # Handle SL order sits open vs MARKET order fills immediately
        if order_type == "SL":
            self._orders[broker_order_id] = OrderStatus.OPEN
            status = OrderStatus.OPEN
            msg = "Paper SL order active"
        else:
            self._orders[broker_order_id] = OrderStatus.FILLED
            status = OrderStatus.FILLED
            msg = "Paper order filled"

            # Log fill record
            fill = PaperFill(
                order_id=broker_order_id,
                simulated_fill_price=simulated_fill_price,
                slippage=slippage,
                brokerage_charged=brokerage,
            )
            await self._repository.save_fill(
                fill=fill,
                symbol=symbol,
                direction=direction,
                quantity=order.quantity,
                requested_price=ltp,
            )

            # If this is a SELL fill, settle the P&L
            if direction == "SELL":
                # Find active position to get entry price
                active_pos = None
                # Since we only have one active position, query database or memory
                # Let's query position_repository
                # Let's get the latest position for symbol
                # Check for active position in position_repository
                # Get the latest position record
                # We can just fetch the latest open position from repository
                async with self._position_repository._database_manager.session() as session:
                    # Import models and execute
                    from backend.app.core.database.models import PositionRecord
                    from sqlalchemy import select
                    result = await session.execute(
                        select(PositionRecord)
                        .where(PositionRecord.symbol == symbol)
                        .order_by(PositionRecord.created_at.desc())
                        .limit(1)
                    )
                    record = result.scalar_one_or_none()
                    if record:
                        entry_price = record.entry_price
                    else:
                        entry_price = ltp

                pnl = (simulated_fill_price - entry_price) * order.quantity
                # Charge the FULL statutory round-trip cost (STT/exchange/SEBI/
                # GST/stamp), not just one ₹20 leg — otherwise paper P&L flatters
                # the strategy by several times the real cost drag.
                costs = indian_option_round_trip_cost(
                    buy_turnover=entry_price * order.quantity,
                    sell_turnover=simulated_fill_price * order.quantity,
                    brokerage_per_order=FLAT_BROKERAGE_FEE,
                )
                await self._account_manager.settle_position(pnl=pnl, brokerage=costs.total)

        self._orders[broker_order_id] = status
        return OrderResponse(
            broker_order_id=broker_order_id,
            status=status,
            message=msg,
        )

    async def get_order_status(self, broker_order_id: str) -> OrderStatus:
        """Query the status of a placed paper order."""
        return self._orders.get(broker_order_id, OrderStatus.PENDING)

    async def cancel_order(self, broker_order_id: str) -> bool:
        """Cancel a paper order."""
        if broker_order_id in self._orders:
            # If cancelling a BUY order, release its margin
            # (In standard flow SL exit order is SELL, so no margin locked. But let's check)
            self._orders[broker_order_id] = OrderStatus.CANCELLED
            return True
        return False

    async def get_funds(self) -> FundsResponse:
        """Query the paper account's available funds."""
        account = await self._account_manager.get_account()
        return FundsResponse(
            available_cash=account.available_margin,
            used_margin=account.used_margin,
            total_balance=account.balance,
        )
