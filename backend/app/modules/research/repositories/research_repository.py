"""Research Repository for database persistence."""

from datetime import datetime, UTC
from uuid import UUID, uuid4
from typing import Dict, List, Optional, Any
from sqlalchemy import select, update

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    ResearchSessionRecord,
    EvidenceRecord,
    EvidenceGraphRecord,
    AgentStatisticsRecord,
    AgentResearchReportRecord,
)
from backend.app.modules.research.domain.entities import (
    Evidence,
    EvidenceGraph,
    ResearchReport,
    AgentStats,
)
from backend.app.modules.research.domain.enums import ResearchStatus, AgentImportance


class ResearchRepository:
    """Persistence boundaries for research sessions, agent metrics, contradiction graphs, and finalized reports."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save_session(self, session_id: UUID, opportunity_id: UUID, status: ResearchStatus) -> None:
        """Create a new research coordination session in the database."""
        async with self._database_manager.session() as session:
            rec = ResearchSessionRecord(
                session_id=session_id,
                opportunity_id=opportunity_id,
                status=status.value,
                start_time=datetime.now(UTC),
            )
            session.add(rec)
            await session.commit()

    async def update_session_status(self, session_id: UUID, status: ResearchStatus) -> None:
        """Update session lifecycle state and log completion timestamp if finished."""
        async with self._database_manager.session() as session:
            values: Dict[str, Any] = {"status": status.value}
            if status in [ResearchStatus.COMPLETED, ResearchStatus.FAILED]:
                values["end_time"] = datetime.now(UTC)

            await session.execute(
                update(ResearchSessionRecord)
                .where(ResearchSessionRecord.session_id == session_id)
                .values(**values)
            )
            await session.commit()

    async def save_evidence(self, session_id: UUID, ev: Evidence) -> None:
        """Save a single agent finding record."""
        async with self._database_manager.session() as session:
            rec = EvidenceRecord(
                evidence_id=uuid4(),
                session_id=session_id,
                agent_name=ev.agent,
                finding=ev.finding,
                confidence=ev.confidence,
                weight=ev.weight,
                importance=ev.importance.value,
                reasoning=ev.reasoning,
                supporting_data={"data": ev.supporting_data},
            )
            session.add(rec)
            await session.commit()

    async def save_graph(self, session_id: UUID, graph: EvidenceGraph) -> None:
        """Persist compiled Evidence Graph relationship structure."""
        async with self._database_manager.session() as session:
            rec = EvidenceGraphRecord(
                graph_id=uuid4(),
                session_id=session_id,
                nodes={"nodes": graph.nodes},
                edges={"edges": graph.edges},
            )
            session.add(rec)
            await session.commit()

    async def save_report(self, report: ResearchReport) -> None:
        """Save final research report."""
        async with self._database_manager.session() as session:
            rec = AgentResearchReportRecord(
                report_id=report.report_id,
                opportunity_id=report.opportunity_id,
                selected_agents={"agents": report.selected_agents},
                overall_research_confidence=report.overall_research_confidence,
                summary=report.summary,
                contradictions={"items": report.contradictions},
                missing_evidence={"items": report.missing_evidence},
                created_at=report.created_at,
            )
            session.add(rec)
            await session.commit()

    async def get_report(self, opportunity_id: UUID) -> Optional[ResearchReport]:
        """Fetch report for an opportunity."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(AgentResearchReportRecord).where(AgentResearchReportRecord.opportunity_id == opportunity_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            if rec:
                return ResearchReport(
                    report_id=rec.report_id,
                    opportunity_id=rec.opportunity_id,
                    selected_agents=rec.selected_agents.get("agents", []),
                    evidence_graph=EvidenceGraph(nodes=[], edges=[]),  # Lazy load placeholder
                    supporting_evidence=[],
                    contradictions=rec.contradictions.get("items", []),
                    missing_evidence=rec.missing_evidence.get("items", []),
                    overall_research_confidence=rec.overall_research_confidence,
                    summary=rec.summary,
                    created_at=rec.created_at,
                )
        return None

    async def get_agent_stats(self) -> Dict[str, AgentStats]:
        """Retrieve performance statistics for all agents from database."""
        async with self._database_manager.session() as session:
            result = await session.execute(select(AgentStatisticsRecord))
            recs = result.scalars().all()
            
            stats_dict = {}
            for r in recs:
                stats_dict[r.agent_name] = AgentStats(
                    agent_name=r.agent_name,
                    precision=r.precision,
                    recall=r.recall,
                    accuracy=r.accuracy,
                    profitable_contribution=r.profitable_contribution,
                    false_positive_rate=r.false_positive_rate,
                    false_negative_rate=r.false_negative_rate,
                )
            
            # Fill default fallback stats for the 9 standard agents if missing in DB
            from backend.app.modules.research.domain.enums import AgentName
            for agent in AgentName:
                if agent.value not in stats_dict:
                    stats_dict[agent.value] = AgentStats(agent_name=agent.value)

            return stats_dict

    async def save_agent_stats(self, stats: AgentStats) -> None:
        """Update or insert agent effectiveness statistics."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(AgentStatisticsRecord).where(AgentStatisticsRecord.agent_name == stats.agent_name).limit(1)
            )
            rec = result.scalar_one_or_none()
            if rec:
                rec.precision = stats.precision
                rec.recall = stats.recall
                rec.accuracy = stats.accuracy
                rec.profitable_contribution = stats.profitable_contribution
                rec.false_positive_rate = stats.false_positive_rate
                rec.false_negative_rate = stats.false_negative_rate
            else:
                new_rec = AgentStatisticsRecord(
                    stat_id=uuid4(),
                    agent_name=stats.agent_name,
                    precision=stats.precision,
                    recall=stats.recall,
                    accuracy=stats.accuracy,
                    profitable_contribution=stats.profitable_contribution,
                    false_positive_rate=stats.false_positive_rate,
                    false_negative_rate=stats.false_negative_rate,
                )
                session.add(new_rec)
            await session.commit()
