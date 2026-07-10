"""Exit recommendation repository."""

from uuid import UUID
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import ExitRecommendationRecord
from backend.app.modules.ai.position.domain.entities import ExitEvaluation, PositionSnapshot


class ExitRecommendationRepository:
    """Persistence boundary for exit recommendations."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, snapshot: PositionSnapshot, eval_res: ExitEvaluation) -> None:
        """Persist a new exit recommendation."""
        import uuid

        async with self._database_manager.session() as session:
            record = ExitRecommendationRecord(
                recommendation_id=uuid.uuid4(),
                position_id=snapshot.position_id,
                correlation_id=snapshot.position_id,  # Correlation ID mapped to position/workflow
                action=eval_res.action.value,
                reasoning=eval_res.reasoning,
                confidence=eval_res.confidence,
                pnl_at_evaluation=snapshot.pnl,
                elapsed_minutes=snapshot.elapsed_minutes,
                llm_raw_response=eval_res.raw_response,
            )
            session.add(record)
            await session.commit()
