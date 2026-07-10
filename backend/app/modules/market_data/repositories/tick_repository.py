"""Tick repository."""

from uuid import uuid4

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import TickRecord
from backend.app.modules.market_data.domain.entities import Tick


class TickRepository:
    """Persistence boundary for live ticks."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, tick: Tick) -> None:
        """Persist a tick."""

        async with self._database_manager.session() as session:
            session.add(
                TickRecord(
                    tick_id=uuid4(),
                    symbol=tick.symbol,
                    price=tick.price,
                    volume=tick.volume,
                    oi=tick.oi,
                    timestamp=tick.timestamp,
                ),
            )
            await session.commit()

    async def get_latest(self, symbol: str) -> Tick | None:
        """Return the latest tick for a symbol."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TickRecord)
                .where(TickRecord.symbol == symbol.upper())
                .order_by(TickRecord.timestamp.desc())
                .limit(1),
            )
            record = result.scalar_one_or_none()
            return _tick_from_record(record) if record else None


def _tick_from_record(record: TickRecord) -> Tick:
    return Tick(
        symbol=record.symbol,
        price=record.price,
        volume=record.volume,
        oi=record.oi,
        timestamp=record.timestamp,
    )
