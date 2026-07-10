"""Learning repository for trade analysis persistence."""

from uuid import UUID

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import TradeAnalysisRecord
from backend.app.modules.learning.domain.entities import AgentScore, TradeAnalysis


def _analysis_from_record(rec: TradeAnalysisRecord) -> TradeAnalysis:
    return TradeAnalysis(
        analysis_id=rec.analysis_id,
        position_id=rec.position_id,
        correlation_id=rec.correlation_id,
        outcome=rec.outcome,  # type: ignore[arg-type]
        research_quality_score=rec.research_quality_score,
        decision_quality_score=rec.decision_quality_score,
        execution_quality_score=rec.execution_quality_score,
        agent_scores=[AgentScore(**s) for s in rec.agent_scores],
        lessons_learned=rec.lessons_learned,
    )


class LearningRepository:
    """Persistence boundary for trade analyses."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, analysis: TradeAnalysis) -> None:
        """Persist a trade analysis."""
        async with self._database_manager.session() as session:
            record = TradeAnalysisRecord(
                analysis_id=analysis.analysis_id,
                position_id=analysis.position_id,
                correlation_id=analysis.correlation_id,
                outcome=analysis.outcome,
                research_quality_score=analysis.research_quality_score,
                decision_quality_score=analysis.decision_quality_score,
                execution_quality_score=analysis.execution_quality_score,
                agent_scores=[s.model_dump() for s in analysis.agent_scores],
                lessons_learned=analysis.lessons_learned,
            )
            session.add(record)
            await session.commit()

    async def get(self, correlation_id: UUID) -> TradeAnalysis | None:
        """Retrieve the trade analysis associated with a correlation ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeAnalysisRecord)
                .where(TradeAnalysisRecord.correlation_id == correlation_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _analysis_from_record(record) if record else None

    async def get_recent(self, limit: int = 100) -> list[TradeAnalysis]:
        """Fetch the most recent trade analyses."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeAnalysisRecord)
                .order_by(TradeAnalysisRecord.created_at.desc())
                .limit(limit)
            )
            records = result.scalars().all()
            return [_analysis_from_record(r) for r in records]
