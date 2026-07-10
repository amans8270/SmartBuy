"""Position persistence repository."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import PositionRecord
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import PositionStatus


def _position_from_record(rec: PositionRecord) -> ActivePosition:
    return ActivePosition(
        position_id=rec.position_id,
        correlation_id=rec.correlation_id,
        symbol=rec.symbol,
        option_type=rec.option_type, # type: ignore[arg-type]
        strike_price=rec.strike_price,
        entry_price=rec.entry_price,
        current_price=rec.current_price,
        quantity=rec.quantity,
        initial_stop_loss=rec.initial_stop_loss,
        current_stop_loss=rec.current_stop_loss,
        target_1=rec.target_1,
        target_2=rec.target_2,
        pnl=rec.pnl,
        pnl_percent=rec.pnl_percent,
        status=PositionStatus(rec.status),
        highest_price_since_entry=rec.highest_price_since_entry,
        lowest_price_since_entry=rec.lowest_price_since_entry,
        entry_time=rec.entry_time,
        exit_time=rec.exit_time,
        exit_price=rec.exit_price,
        exit_reason=rec.exit_reason,
    )


class PositionRepository:
    """Persistence boundary for positions."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, position: ActivePosition) -> None:
        """Persist a new position."""
        async with self._database_manager.session() as session:
            record = PositionRecord(
                position_id=position.position_id,
                correlation_id=position.correlation_id,
                symbol=position.symbol,
                option_type=position.option_type,
                strike_price=position.strike_price,
                entry_price=position.entry_price,
                current_price=position.current_price,
                quantity=position.quantity,
                initial_stop_loss=position.initial_stop_loss,
                current_stop_loss=position.current_stop_loss,
                target_1=position.target_1,
                target_2=position.target_2,
                pnl=position.pnl,
                pnl_percent=position.pnl_percent,
                status=position.status,
                highest_price_since_entry=position.highest_price_since_entry,
                lowest_price_since_entry=position.lowest_price_since_entry,
                entry_time=position.entry_time,
                exit_time=position.exit_time,
                exit_price=position.exit_price,
                exit_reason=position.exit_reason,
            )
            session.add(record)
            await session.commit()

    async def update(self, position: ActivePosition) -> None:
        """Update an existing position record."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(PositionRecord)
                .where(PositionRecord.position_id == position.position_id)
                .values(
                    current_price=position.current_price,
                    current_stop_loss=position.current_stop_loss,
                    pnl=position.pnl,
                    pnl_percent=position.pnl_percent,
                    status=position.status,
                    highest_price_since_entry=position.highest_price_since_entry,
                    lowest_price_since_entry=position.lowest_price_since_entry,
                    exit_time=position.exit_time,
                    exit_price=position.exit_price,
                    exit_reason=position.exit_reason,
                    updated_at=datetime.now(UTC),
                )
            )
            await session.commit()

    async def get(self, position_id: UUID) -> ActivePosition | None:
        """Retrieve a position by ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(PositionRecord)
                .where(PositionRecord.position_id == position_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _position_from_record(record) if record else None

    async def get_by_correlation_id(self, correlation_id: UUID) -> ActivePosition | None:
        """Retrieve the latest position for a correlation ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(PositionRecord)
                .where(PositionRecord.correlation_id == correlation_id)
                .order_by(PositionRecord.created_at.desc())
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _position_from_record(record) if record else None

    async def get_closed_positions(
        self, limit: int = 50, offset: int = 0
    ) -> list[ActivePosition]:
        """Retrieve closed positions, paginated."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(PositionRecord)
                .where(PositionRecord.status.in_(["CLOSED", "EXIT_TRIGGERED"]))
                .order_by(PositionRecord.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            return [_position_from_record(r) for r in result.scalars().all()]
