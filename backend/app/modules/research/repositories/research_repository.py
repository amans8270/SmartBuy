"""Research repository."""

from uuid import UUID

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import ResearchReportRecord
from backend.app.modules.research.domain.entities import (
    MomentumResult,
    OptionsResult,
    PriceActionResult,
    ResearchReport,
    TrendResult,
)


def _report_from_record(rec: ResearchReportRecord) -> ResearchReport:
    return ResearchReport(
        report_id=rec.report_id,
        correlation_id=rec.correlation_id,
        overall_bias=rec.overall_bias,
        confidence_score=rec.confidence_score,
        trend_analysis=TrendResult(**rec.trend_analysis),
        momentum_analysis=MomentumResult(**rec.momentum_analysis),
        options_analysis=OptionsResult(**rec.options_analysis),
        price_action_analysis=PriceActionResult(**rec.price_action_analysis),
        supporting_evidence=rec.supporting_evidence,
        conflicting_evidence=rec.conflicting_evidence,
        created_at=rec.created_at,
    )


class ResearchRepository:
    """Persistence boundary for research reports."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, report: ResearchReport) -> None:
        """Persist a research report."""

        async with self._database_manager.session() as session:
            record = ResearchReportRecord(
                report_id=report.report_id,
                correlation_id=report.correlation_id,
                overall_bias=report.overall_bias,
                confidence_score=report.confidence_score,
                trend_analysis=report.trend_analysis.model_dump(mode="json"),
                momentum_analysis=report.momentum_analysis.model_dump(mode="json"),
                options_analysis=report.options_analysis.model_dump(mode="json"),
                price_action_analysis=report.price_action_analysis.model_dump(mode="json"),
                supporting_evidence=report.supporting_evidence,
                conflicting_evidence=report.conflicting_evidence,
                created_at=report.created_at,
            )
            session.add(record)
            await session.commit()

    async def get(self, correlation_id: UUID) -> ResearchReport | None:
        """Retrieve the latest research report for a correlation ID."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(ResearchReportRecord)
                .where(ResearchReportRecord.correlation_id == correlation_id)
                .order_by(ResearchReportRecord.created_at.desc())
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _report_from_record(record) if record else None
