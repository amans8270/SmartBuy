"""Risk assessment repository."""

from uuid import UUID

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import RiskAssessmentRecord
from backend.app.modules.risk.domain.entities import RiskAssessment, RiskCheck


def _assessment_from_record(rec: RiskAssessmentRecord) -> RiskAssessment:
    return RiskAssessment(
        assessment_id=rec.assessment_id,
        correlation_id=rec.correlation_id,
        decision=rec.decision,  # type: ignore[arg-type]
        calculated_quantity=rec.calculated_quantity,
        position_value=rec.position_value,
        max_loss_amount=rec.max_loss_amount,
        daily_loss_used_today=rec.daily_loss_used_today,
        daily_loss_remaining=rec.daily_loss_remaining,
        checks=[RiskCheck(**c) for c in rec.checks],
        created_at=rec.created_at,
    )


class RiskRepository:
    """Persistence boundary for risk assessments."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, assessment: RiskAssessment) -> None:
        """Persist a risk assessment."""
        async with self._database_manager.session() as session:
            record = RiskAssessmentRecord(
                assessment_id=assessment.assessment_id,
                correlation_id=assessment.correlation_id,
                decision=assessment.decision,
                calculated_quantity=assessment.calculated_quantity,
                position_value=assessment.position_value,
                max_loss_amount=assessment.max_loss_amount,
                daily_loss_used_today=assessment.daily_loss_used_today,
                daily_loss_remaining=assessment.daily_loss_remaining,
                checks=[c.model_dump() for c in assessment.checks],
                created_at=assessment.created_at,
            )
            session.add(record)
            await session.commit()

    async def get(self, correlation_id: UUID) -> RiskAssessment | None:
        """Retrieve the latest risk assessment for a correlation ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(RiskAssessmentRecord)
                .where(RiskAssessmentRecord.correlation_id == correlation_id)
                .order_by(RiskAssessmentRecord.created_at.desc())
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _assessment_from_record(record) if record else None
