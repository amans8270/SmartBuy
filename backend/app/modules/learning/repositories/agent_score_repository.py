"""Agent score repository for storing rolling performance records."""

from datetime import UTC, datetime, timedelta
from typing import Sequence
from sqlalchemy import select, delete

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import AgentScoreRecord
from backend.app.modules.learning.domain.entities import AgentPerformanceRecord


def _record_from_model(rec: AgentScoreRecord) -> AgentPerformanceRecord:
    return AgentPerformanceRecord(
        agent_name=rec.agent_name,
        metric=rec.metric,
        score=rec.score,
        period=rec.period,
        trade_count=rec.trade_count,
        win_count=rec.win_count,
        loss_count=rec.loss_count,
        avg_pnl=rec.avg_pnl,
    )


class AgentScoreRepository:
    """Persistence boundary for agent performance scores."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, record: AgentPerformanceRecord) -> None:
        """Persist or update an agent performance record."""
        import uuid

        async with self._database_manager.session() as session:
            # We overwrite the latest metrics for the agent to avoid growing the table indefinitely
            # but keep a historical log.
            db_record = AgentScoreRecord(
                score_id=uuid.uuid4(),
                agent_name=record.agent_name,
                metric=record.metric,
                score=record.score,
                period=record.period,
                trade_count=record.trade_count,
                win_count=record.win_count,
                loss_count=record.loss_count,
                avg_pnl=record.avg_pnl,
            )
            session.add(db_record)
            await session.commit()

    async def get_rolling_scores(self, agent_name: str, days: int = 30) -> list[AgentPerformanceRecord]:
        """Fetch historical rolling performance scores for a specific agent."""
        cutoff = datetime.now(UTC) - timedelta(days=days)
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(AgentScoreRecord)
                .where(AgentScoreRecord.agent_name == agent_name)
                .where(AgentScoreRecord.recorded_at >= cutoff)
                .order_by(AgentScoreRecord.recorded_at.desc())
            )
            records = result.scalars().all()
            return [_record_from_model(r) for r in records]

    async def get_latest(self, agent_name: str) -> AgentPerformanceRecord | None:
        """Get the latest recorded performance record for an agent."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(AgentScoreRecord)
                .where(AgentScoreRecord.agent_name == agent_name)
                .order_by(AgentScoreRecord.recorded_at.desc())
                .limit(1)
            )
            rec = result.scalar_one_or_none()
            return _record_from_model(rec) if rec else None

    async def get_all_latest(self) -> list[AgentPerformanceRecord]:
        """Get the latest recorded performance records for all agents."""
        async with self._database_manager.session() as session:
            # Distinct on agent_name ordering by recorded_at desc
            # Since SQLAlchemy distinct behavior can vary across databases, we do a group subquery or a simple fetch and python-side unique filtering
            result = await session.execute(
                select(AgentScoreRecord)
                .order_by(AgentScoreRecord.recorded_at.desc())
            )
            records = result.scalars().all()
            seen = set()
            latest_records = []
            for r in records:
                if r.agent_name not in seen:
                    seen.add(r.agent_name)
                    latest_records.append(_record_from_model(r))
            return latest_records
