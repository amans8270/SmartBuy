"""HoldingRepository implementation."""

from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import BrokerHoldingRecord
from backend.app.modules.broker.domain.entities import BrokerHolding


class HoldingRepository:
    """Handles caching of broker holdings."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    async def save(self, holding: BrokerHolding) -> None:
        """Upsert a holding."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerHoldingRecord, holding.holding_id)
            if record:
                record.average_price = holding.average_price
                record.quantity = holding.quantity
                record.current_value = holding.current_value
            else:
                record = BrokerHoldingRecord(
                    holding_id=holding.holding_id,
                    symbol=holding.symbol,
                    average_price=holding.average_price,
                    quantity=holding.quantity,
                    current_value=holding.current_value,
                )
                session.add(record)
            await session.commit()

    async def save_all(self, holdings: list[BrokerHolding]) -> None:
        """Save a batch of holdings."""
        for h in holdings:
            await self.save(h)

    async def get_all(self) -> list[BrokerHolding]:
        """Fetch all stored holdings."""
        async with self._db_manager.session() as session:
            result = await session.execute(select(BrokerHoldingRecord))
            return [
                BrokerHolding(
                    holding_id=r.holding_id,
                    symbol=r.symbol,
                    average_price=r.average_price,
                    quantity=r.quantity,
                    current_value=r.current_value,
                )
                for r in result.scalars().all()
            ]

    async def delete_all(self) -> None:
        """Clear holding records."""
        async with self._db_manager.session() as session:
            result = await session.execute(select(BrokerHoldingRecord))
            for record in result.scalars().all():
                await session.delete(record)
            await session.commit()
