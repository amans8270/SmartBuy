"""Paper trading engine unit tests."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.broker.domain.entities import (
    BrokerOrder,
    OrderSide,
    OrderStatus,
    OrderType,
)
from backend.app.modules.paper_trading.domain.entities import PaperAccount
from backend.app.modules.paper_trading.services.paper_account_manager import PaperAccountManager
from backend.app.modules.paper_trading.services.paper_broker_connection import PaperBrokerConnection


class TestPaperTrading:
    def _make_mocks(self, balance: float = 100000.0):
        # Repos
        repo = MagicMock()
        account = PaperAccount(
            balance=balance,
            used_margin=0.0,
            available_margin=balance,
            total_pnl=0.0,
        )
        repo.get_account = AsyncMock(return_value=account)
        repo.save_account = AsyncMock(side_effect=lambda a: account.model_validate(a.model_dump()))
        repo.save_fill = AsyncMock()
        repo.clear_all_data = AsyncMock()

        manager = PaperAccountManager(repo)

        # Redis mock
        redis_client = AsyncMock()
        redis_client.get = AsyncMock(return_value="100.0")  # mock LTP 100.0
        redis_manager = MagicMock()
        redis_manager.client = redis_client

        position_repo = MagicMock()

        broker = PaperBrokerConnection(
            redis_manager=redis_manager,
            paper_repository=repo,
            paper_account_manager=manager,
            position_repository=position_repo,
        )

        return broker, manager, repo, redis_client

    @pytest.mark.asyncio
    async def test_paper_broker_rejects_insufficient_margin(self) -> None:
        # Set balance to ₹100
        broker, manager, repo, redis_client = self._make_mocks(balance=100.0)

        order = BrokerOrder(
            correlation_id=uuid4(),
            symbol="NIFTY",
            direction=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=100,  # requires 100 * 100 = ₹10,000 margin
            price=100.0,
        )

        resp = await broker.place_order(order, check_market_hours=False)
        assert resp.status == OrderStatus.REJECTED
        assert "Insufficient" in resp.message

        account = await manager.get_account()
        assert account.balance == 100.0

    @pytest.mark.asyncio
    async def test_paper_broker_applies_slippage_and_brokerage(self) -> None:
        # Set balance to ₹100,000
        broker, manager, repo, redis_client = self._make_mocks(balance=100000.0)

        order = BrokerOrder(
            correlation_id=uuid4(),
            symbol="NIFTY",
            direction=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=50,
            price=100.0,
        )

        resp = await broker.place_order(order, check_market_hours=False)
        assert resp.status == OrderStatus.FILLED

        repo.save_fill.assert_called_once()
        fill = repo.save_fill.call_args[1]["fill"]
        # Assert fill price is not exactly 100.00 (due to slippage)
        assert fill.simulated_fill_price != 100.00
        assert fill.slippage > 0.0
        assert fill.brokerage_charged == 20.0  # standard ₹20 flat fee

    @pytest.mark.asyncio
    async def test_paper_account_reset(self) -> None:
        broker, manager, repo, redis_client = self._make_mocks(balance=50000.0)
        
        # Reset account back to default
        account = await manager.reset_account(initial_balance=100000.0)
        assert account.balance == 100000.0
        repo.clear_all_data.assert_called_once()

    @pytest.mark.asyncio
    async def test_paper_account_update_capital(self) -> None:
        broker, manager, repo, redis_client = self._make_mocks(balance=50000.0)
        
        # Update capital without wiping trade data
        account = await manager.update_capital(new_balance=250000.0)
        assert account.balance == 250000.0
        assert account.available_margin == 250000.0
        repo.clear_all_data.assert_not_called()

