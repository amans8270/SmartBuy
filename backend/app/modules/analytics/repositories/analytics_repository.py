"""Analytics repository for retrieving closed trade records."""

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import PositionRecord


class AnalyticsRepository:
    """Persistence boundary for executing analytics queries."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get_closed_positions(self) -> list[PositionRecord]:
        """Fetch all closed positions from the database sorted by exit time."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(PositionRecord)
                .where(PositionRecord.status.in_(["CLOSED", "EXIT_TRIGGERED"]))
                .order_by(PositionRecord.exit_time.asc())
            )
            return list(result.scalars().all())
