"""Debate Engine Repository for DB persistence."""

from datetime import datetime, UTC
from uuid import UUID, uuid4
from typing import Dict, List, Optional, Any
from sqlalchemy import select, update

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    DebateSessionRecord,
    BullCaseRecord,
    BearCaseRecord,
    RiskCaseRecord,
    DebateReportRecord,
)
from backend.app.modules.debate_engine.domain.entities import (
    BullCase,
    BearCase,
    RiskCase,
    CounterEvidence,
    DebateConsensus,
    DebateReport,
)
from backend.app.modules.debate_engine.domain.enums import DebateStatus, DebateStance, DebateOutcome


class DebateRepository:
    """Persistence boundaries for debate sessions, individual stance cases, and finalized debate reports."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save_session(self, session_id: UUID, opportunity_id: UUID, status: DebateStatus) -> None:
        """Log a new debate session metadata in the database."""
        async with self._database_manager.session() as session:
            rec = DebateSessionRecord(
                session_id=session_id,
                opportunity_id=opportunity_id,
                status=status.value,
                start_time=datetime.now(UTC),
            )
            session.add(rec)
            await session.commit()

    async def update_session_status(self, session_id: UUID, status: DebateStatus) -> None:
        """Update active debate session status."""
        async with self._database_manager.session() as session:
            values: Dict[str, Any] = {"status": status.value}
            if status in [DebateStatus.COMPLETED, DebateStatus.FAILED]:
                values["end_time"] = datetime.now(UTC)

            await session.execute(
                update(DebateSessionRecord)
                .where(DebateSessionRecord.session_id == session_id)
                .values(**values)
            )
            await session.commit()

    async def save_bull_case(self, session_id: UUID, case: BullCase) -> None:
        """Save Bull Case details to DB."""
        async with self._database_manager.session() as session:
            rec = BullCaseRecord(
                case_id=uuid4(),
                session_id=session_id,
                confidence=case.confidence,
                arguments={"arguments": case.arguments},
            )
            session.add(rec)
            await session.commit()

    async def save_bear_case(self, session_id: UUID, case: BearCase) -> None:
        """Save Bear Case details to DB."""
        async with self._database_manager.session() as session:
            rec = BearCaseRecord(
                case_id=uuid4(),
                session_id=session_id,
                confidence=case.confidence,
                arguments={"arguments": case.arguments},
            )
            session.add(rec)
            await session.commit()

    async def save_risk_case(self, session_id: UUID, case: RiskCase) -> None:
        """Save Risk Case details to DB."""
        async with self._database_manager.session() as session:
            rec = RiskCaseRecord(
                case_id=uuid4(),
                session_id=session_id,
                confidence=case.confidence,
                risks={"risks": case.risks},
            )
            session.add(rec)
            await session.commit()

    async def save_debate_report(self, opportunity_id: UUID, report: DebateReport) -> None:
        """Persist finalized debate report to DB."""
        async with self._database_manager.session() as session:
            rec = DebateReportRecord(
                debate_id=report.debate_id,
                opportunity_id=opportunity_id,
                bull_case=report.bull_case.model_dump(),
                bear_case=report.bear_case.model_dump(),
                risk_case=report.risk_case.model_dump(),
                counter_evidence={"items": [c.model_dump() for c in report.counter_evidence]},
                consensus=report.consensus.model_dump(),
                timestamp=report.timestamp,
            )
            session.add(rec)
            await session.commit()

    async def get_debate_report(self, opportunity_id: UUID) -> Optional[DebateReport]:
        """Retrieve debate report for a specific opportunity."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(DebateReportRecord).where(DebateReportRecord.opportunity_id == opportunity_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            if rec:
                # Reconstruct child objects from JSON dicts
                bull = BullCase(**rec.bull_case)
                bear = BearCase(**rec.bear_case)
                risk = RiskCase(**rec.risk_case)
                
                counter_list = []
                for item in rec.counter_evidence.get("items", []):
                    counter_list.append(CounterEvidence(**item))
                    
                consensus = DebateConsensus(**rec.consensus)

                return DebateReport(
                    debate_id=rec.debate_id,
                    bull_case=bull,
                    bear_case=bear,
                    risk_case=risk,
                    counter_evidence=counter_list,
                    consensus=consensus,
                    timestamp=rec.timestamp,
                )
        return None
