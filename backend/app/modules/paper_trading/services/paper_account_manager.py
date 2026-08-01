"""Paper trading account manager service."""

import structlog

from backend.app.modules.paper_trading.domain.entities import PaperAccount
from backend.app.modules.paper_trading.repositories.paper_repository import PaperRepository

logger = structlog.get_logger(__name__)


class PaperAccountManager:
    """Manages paper trading account balances and settlements."""

    def __init__(self, paper_repository: PaperRepository) -> None:
        self._repository = paper_repository

    async def get_account(self) -> PaperAccount:
        """Return current PaperAccount state."""
        return await self._repository.get_account()

    async def reset_account(self, initial_balance: float = 100000.0) -> PaperAccount:
        """Wipe all paper trades and reset account balance."""
        await self._repository.clear_all_data()
        account = PaperAccount(
            balance=initial_balance,
            used_margin=0.0,
            available_margin=initial_balance,
            total_pnl=0.0,
        )
        await self._repository.save_account(account)
        logger.info("paper_account_reset", initial_balance=initial_balance)
        return account

    async def update_capital(self, new_balance: float) -> PaperAccount:
        """Modify user paper account capital without deleting trade history logs."""
        account = await self._repository.get_account()
        account.balance = new_balance
        account.available_margin = max(0.0, new_balance - account.used_margin)
        await self._repository.save_account(account)
        logger.info("paper_account_capital_updated", new_balance=new_balance)
        return account

    async def settle_position(self, pnl: float, brokerage: float) -> PaperAccount:
        """Settle a closed position: add P&L, deduct brokerage."""
        account = await self._repository.get_account()
        
        # Realized P&L is added to balance
        account.balance += pnl - brokerage
        # Reset margins
        account.used_margin = 0.0
        account.available_margin = account.balance
        account.total_pnl = 0.0  # reset running pnl

        await self._repository.save_account(account)
        logger.info("paper_position_settled", pnl=pnl, brokerage=brokerage, new_balance=account.balance)
        return account

    async def allocate_margin(self, required_margin: float) -> bool:
        """Deduct margin for an open position. Returns True if successful."""
        account = await self._repository.get_account()
        if account.available_margin < required_margin:
            return False

        account.used_margin += required_margin
        account.available_margin = account.balance - account.used_margin
        await self._repository.save_account(account)
        return True

    async def release_margin(self, margin_to_release: float) -> None:
        """Release margin from a position."""
        account = await self._repository.get_account()
        account.used_margin = max(0.0, account.used_margin - margin_to_release)
        account.available_margin = account.balance - account.used_margin
        await self._repository.save_account(account)
