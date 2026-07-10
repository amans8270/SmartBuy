"""PositionRepository implementation."""

from typing import Optional
from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import BrokerPositionRecord
from backend.app.modules.broker.domain.entities import BrokerPosition


class PositionRepository:
    """Handles caching of broker positions."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    async def save(self, position: BrokerPosition) -> None:
        """Upsert a position in local cache."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerPositionRecord, position.position_key)
            if record:
                record.quantity = position.quantity
                record.entry_price = position.entry_price
                record.current_price = position.current_price
                record.pnl = position.pnl
                record.realized_pnl = position.realized_pnl
                record.unrealized_pnl = position.unrealized_pnl
            else:
                record = BrokerPositionRecord(
                    position_key=position.position_key,
                    symbol=position.symbol,
                    option_type=position.option_type,
                    quantity=position.quantity,
                    entry_price=position.entry_price,
                    current_price=position.current_price,
                    pnl=position.pnl,
                    realized_pnl=position.realized_pnl,
                    unrealized_pnl=position.unrealized_pnl,
                )
                session.add(record)
            await session.commit()

    async def save_all(self, positions: list[BrokerPosition]) -> None:
        """Save a batch of positions."""
        for pos in positions:
            await self.save(pos)

    async def get_all(self) -> list[BrokerPosition]:
        """Retrieve all active positions."""
        async with self._db_manager.session() as session:
            result = await session.execute(select(BrokerPositionRecord))
            return [
                BrokerPosition(
                    position_key=r.position_key,
                    symbol=r.symbol,
                    option_type=r.option_type,
                    quantity=r.quantity,
                    entry_price=r.entry_price,
                    current_price=r.current_price,
                    pnl=r.pnl,
                    realized_pnl=r.realized_pnl,
                    unrealized_pnl=r.unrealized_pnl,
                )
                for r in result.scalars().all()
            ]

    async def delete_all(self) -> None:
        """Clear the position cache."""
        async with self._db_manager.session() as session:
            result = await session.execute(select(BrokerPositionRecord))
            for record in result.scalars().all():
                await session.delete(record)
            await session.commit()
