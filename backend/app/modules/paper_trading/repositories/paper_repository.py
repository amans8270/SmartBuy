"""Paper trading database repository."""

from uuid import UUID, uuid4
from sqlalchemy import select, update, delete

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import PaperAccountRecord, PaperTradeRecord
from backend.app.modules.paper_trading.domain.entities import PaperAccount, PaperFill

DEFAULT_ACCOUNT_ID = UUID("00000000-0000-0000-0000-000000000001")


class PaperRepository:
    """Persistence boundary for paper trading account state and simulated orders."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get_account(self) -> PaperAccount:
        """Retrieve the single paper account state, initializing if absent."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(PaperAccountRecord)
                .where(PaperAccountRecord.account_id == DEFAULT_ACCOUNT_ID)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            if not record:
                # Initialize default account record
                record = PaperAccountRecord(
                    account_id=DEFAULT_ACCOUNT_ID,
                    balance=100000.0,
                    used_margin=0.0,
                    available_margin=100000.0,
                    total_pnl=0.0,
                )
                session.add(record)
                await session.commit()
                # Fetch again or construct
            return PaperAccount(
                balance=record.balance,
                used_margin=record.used_margin,
                available_margin=record.available_margin,
                total_pnl=record.total_pnl,
            )

    async def save_account(self, account: PaperAccount) -> None:
        """Update the paper account database state."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(PaperAccountRecord)
                .where(PaperAccountRecord.account_id == DEFAULT_ACCOUNT_ID)
                .values(
                    balance=account.balance,
                    used_margin=account.used_margin,
                    available_margin=account.available_margin,
                    total_pnl=account.total_pnl,
                )
            )
            await session.commit()

    async def save_fill(
        self,
        fill: PaperFill,
        symbol: str,
        direction: str,
        quantity: int,
        requested_price: float,
    ) -> None:
        """Log a simulated trade fill."""
        async with self._database_manager.session() as session:
            record = PaperTradeRecord(
                trade_id=uuid4(),
                position_id=None,
                order_id=fill.order_id,
                symbol=symbol,
                direction=direction,
                quantity=quantity,
                requested_price=requested_price,
                simulated_fill_price=fill.simulated_fill_price,
                slippage=fill.slippage,
                brokerage_charged=fill.brokerage_charged,
            )
            session.add(record)
            await session.commit()

    async def get_trades(self) -> list[dict]:
        """Retrieve list of all simulated paper trades taken."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(PaperTradeRecord).order_by(PaperTradeRecord.created_at.desc())
            )
            records = result.scalars().all()
            return [
                {
                    "trade_id": str(r.trade_id),
                    "order_id": r.order_id,
                    "symbol": r.symbol,
                    "direction": r.direction,
                    "quantity": r.quantity,
                    "requested_price": r.requested_price,
                    "simulated_fill_price": r.simulated_fill_price,
                    "slippage": r.slippage,
                    "brokerage_charged": r.brokerage_charged,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in records
            ]

    async def clear_all_data(self) -> None:
        """Reset paper account and delete all trade logs."""
        async with self._database_manager.session() as session:
            await session.execute(delete(PaperTradeRecord))
            await session.execute(
                update(PaperAccountRecord)
                .where(PaperAccountRecord.account_id == DEFAULT_ACCOUNT_ID)
                .values(
                    balance=100000.0,
                    used_margin=0.0,
                    available_margin=100000.0,
                    total_pnl=0.0,
                )
            )
            await session.commit()
