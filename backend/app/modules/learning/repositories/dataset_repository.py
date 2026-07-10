"""Learning dataset repository for storing LLM fine-tuning entries."""

from uuid import UUID
from sqlalchemy import select, func
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import LearningDatasetRecord
from backend.app.modules.learning.domain.entities import LearningDatasetEntry


def _entry_from_record(rec: LearningDatasetRecord) -> LearningDatasetEntry:
    return LearningDatasetEntry(
        entry_id=rec.entry_id,
        dataset_name=rec.dataset_name,
        trade_id=rec.trade_id,
        correlation_id=rec.correlation_id,
        entry_data=rec.entry_data,
        format=rec.format,
    )


class DatasetRepository:
    """Persistence boundary for fine-tuning dataset records."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, entry: LearningDatasetEntry) -> None:
        """Persist a new dataset entry."""
        async with self._database_manager.session() as session:
            record = LearningDatasetRecord(
                entry_id=entry.entry_id,
                dataset_name=entry.dataset_name,
                trade_id=entry.trade_id,
                correlation_id=entry.correlation_id,
                entry_data=entry.entry_data,
                format=entry.format,
            )
            session.add(record)
            await session.commit()

    async def get_count(self, dataset_name: str = "post_mortem") -> int:
        """Get the total count of records in a dataset."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(func.count(LearningDatasetRecord.entry_id))
                .where(LearningDatasetRecord.dataset_name == dataset_name)
            )
            return result.scalar() or 0

    async def get_recent(self, dataset_name: str, limit: int = 100) -> list[LearningDatasetEntry]:
        """Fetch the most recent dataset entries."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(LearningDatasetRecord)
                .where(LearningDatasetRecord.dataset_name == dataset_name)
                .order_by(LearningDatasetRecord.created_at.desc())
                .limit(limit)
            )
            records = result.scalars().all()
            return [_entry_from_record(r) for r in records]
