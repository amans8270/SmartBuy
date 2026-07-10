"""Journal repository for persisting trade logs."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update, or_, cast, String

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import JournalEntryRecord
from backend.app.modules.trade_journal.domain.entities import JournalEntry


def _entry_from_record(rec: JournalEntryRecord) -> JournalEntry:
    return JournalEntry(
        entry_id=rec.entry_id,
        position_id=rec.position_id,
        trade_date=rec.trade_date,
        symbol=rec.symbol,
        option_type=rec.option_type,
        strike=rec.strike,
        entry_price=rec.entry_price,
        exit_price=rec.exit_price,
        quantity=rec.quantity,
        pnl=rec.pnl,
        setup_description=rec.setup_description,
        entry_reasoning=rec.entry_reasoning,
        exit_reasoning=rec.exit_reasoning,
        lessons_learned=rec.lessons_learned,
        emotional_state=rec.emotional_state,
        tags=rec.tags,
        user_notes=rec.user_notes,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


class JournalRepository:
    """Persistence boundary for trade journal entries."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, entry: JournalEntry) -> None:
        """Persist a new journal entry."""
        async with self._database_manager.session() as session:
            record = JournalEntryRecord(
                entry_id=entry.entry_id,
                position_id=entry.position_id,
                trade_date=entry.trade_date,
                symbol=entry.symbol,
                option_type=entry.option_type,
                strike=entry.strike,
                entry_price=entry.entry_price,
                exit_price=entry.exit_price,
                quantity=entry.quantity,
                pnl=entry.pnl,
                setup_description=entry.setup_description,
                entry_reasoning=entry.entry_reasoning,
                exit_reasoning=entry.exit_reasoning,
                lessons_learned=entry.lessons_learned,
                emotional_state=entry.emotional_state,
                tags=entry.tags,
                user_notes=entry.user_notes,
                created_at=entry.created_at,
                updated_at=entry.updated_at,
            )
            session.add(record)
            await session.commit()

    async def update(self, entry: JournalEntry) -> None:
        """Update an existing journal entry."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(JournalEntryRecord)
                .where(JournalEntryRecord.entry_id == entry.entry_id)
                .values(
                    emotional_state=entry.emotional_state,
                    tags=entry.tags,
                    user_notes=entry.user_notes,
                    updated_at=datetime.now(UTC),
                )
            )
            await session.commit()

    async def get(self, entry_id: UUID) -> JournalEntry | None:
        """Retrieve a journal entry by ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(JournalEntryRecord)
                .where(JournalEntryRecord.entry_id == entry_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _entry_from_record(record) if record else None

    async def get_by_position_id(self, position_id: UUID) -> JournalEntry | None:
        """Retrieve a journal entry by position ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(JournalEntryRecord)
                .where(JournalEntryRecord.position_id == position_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _entry_from_record(record) if record else None

    async def list_paginated(self, limit: int = 20, offset: int = 0) -> list[JournalEntry]:
        """Retrieve a paginated list of journal entries."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(JournalEntryRecord)
                .order_by(JournalEntryRecord.trade_date.desc())
                .limit(limit)
                .offset(offset)
            )
            return [_entry_from_record(r) for r in result.scalars().all()]

    async def search(self, query: str) -> list[JournalEntry]:
        """Perform simple PostgreSQL full-text / case-insensitive search across entries."""
        async with self._database_manager.session() as session:
            pattern = f"%{query}%"
            result = await session.execute(
                select(JournalEntryRecord)
                .where(
                    or_(
                        JournalEntryRecord.setup_description.ilike(pattern),
                        JournalEntryRecord.lessons_learned.ilike(pattern),
                        JournalEntryRecord.user_notes.ilike(pattern),
                        cast(JournalEntryRecord.tags, String).ilike(pattern),
                    )
                )
                .order_by(JournalEntryRecord.trade_date.desc())
            )
            return [_entry_from_record(r) for r in result.scalars().all()]
