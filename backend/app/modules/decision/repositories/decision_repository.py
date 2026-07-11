"""Decision Repository for DB persistence."""

from datetime import datetime, UTC
from uuid import UUID, uuid4
from typing import Dict, List, Optional, Any
from sqlalchemy import select, update

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    DecisionSessionRecord,
    DecisionReportRecord,
    DecisionStatisticsRecord,
    RecommendationHistoryRecord,
    DecisionEventRecord,
)
from backend.app.modules.decision.domain.entities import DecisionReport
from backend.app.modules.decision.domain.enums import DecisionRecommendation, TradeQuality, DecisionStatus


class DecisionRepository:
    """Persistence boundaries for decision sessions, history audit, and statistical aggregates."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save_session(self, session_id: UUID, opportunity_id: UUID, status: DecisionStatus) -> None:
        """Create a new decision coordination session in the database."""
        async with self._database_manager.session() as session:
            rec = DecisionSessionRecord(
                session_id=session_id,
                opportunity_id=opportunity_id,
                status=status.value,
                start_time=datetime.now(UTC),
            )
            session.add(rec)
            await session.commit()

    async def update_session_status(self, session_id: UUID, status: DecisionStatus) -> None:
        """Update session status state and completion timestamp."""
        async with self._database_manager.session() as session:
            values: Dict[str, Any] = {"status": status.value}
            if status in [DecisionStatus.COMPLETED, DecisionStatus.FAILED]:
                values["end_time"] = datetime.now(UTC)

            await session.execute(
                update(DecisionSessionRecord)
                .where(DecisionSessionRecord.session_id == session_id)
                .values(**values)
            )
            await session.commit()

    async def save_decision_report(self, opportunity_id: UUID, report: DecisionReport) -> None:
        """Save final decision report."""
        async with self._database_manager.session() as session:
            rec = DecisionReportRecord(
                decision_id=report.decision_id,
                opportunity_id=opportunity_id,
                recommendation=report.recommendation.value,
                confidence=report.confidence,
                quality=report.quality.value,
                probability=report.probability,
                expected_rr=report.expected_rr,
                reasoning={"reasons": report.reasoning},
                timestamp=report.timestamp,
                direction=report.direction,
                expected_holding_time=report.expected_holding_time,
                expiry=report.expiry,
                strike=report.strike,
                entry_zone=report.entry_zone,
                stop_loss_suggestion=report.stop_loss_suggestion,
                target_suggestion=report.target_suggestion,
            )
            session.add(rec)
            await session.commit()

    async def get_decision_report(self, opportunity_id: UUID) -> Optional[DecisionReport]:
        """Fetch decision report for an opportunity."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(DecisionReportRecord).where(DecisionReportRecord.opportunity_id == opportunity_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            if rec:
                return DecisionReport(
                    decision_id=rec.decision_id,
                    recommendation=DecisionRecommendation(rec.recommendation),
                    confidence=rec.confidence,
                    quality=TradeQuality(rec.quality),
                    probability=rec.probability,
                    expected_rr=rec.expected_rr,
                    reasoning=rec.reasoning.get("reasons", []),
                    timestamp=rec.timestamp,
                    direction=rec.direction,
                    expected_holding_time=rec.expected_holding_time,
                    expiry=rec.expiry,
                    strike=rec.strike,
                    entry_zone=rec.entry_zone,
                    stop_loss_suggestion=rec.stop_loss_suggestion,
                    target_suggestion=rec.target_suggestion,
                )
        return None

    async def log_recommendation_history(
        self,
        opportunity_id: UUID,
        recommendation: DecisionRecommendation,
        confidence: float,
    ) -> None:
        """Log recommendation into history logs."""
        async with self._database_manager.session() as session:
            rec = RecommendationHistoryRecord(
                history_id=uuid4(),
                opportunity_id=opportunity_id,
                recommendation=recommendation.value,
                confidence=confidence,
                timestamp=datetime.now(UTC),
            )
            session.add(rec)
            await session.commit()

    async def log_decision_event(self, opportunity_id: UUID, event_type: str) -> None:
        """Log decision event trigger."""
        async with self._database_manager.session() as session:
            rec = DecisionEventRecord(
                event_id=uuid4(),
                opportunity_id=opportunity_id,
                event_type=event_type,
                timestamp=datetime.now(UTC),
            )
            session.add(rec)
            await session.commit()

    async def get_decision_statistics(self) -> Dict[str, int]:
        """Retrieve aggregated decision counts statistics."""
        async with self._database_manager.session() as session:
            result = await session.execute(select(DecisionStatisticsRecord).limit(1))
            rec = result.scalar_one_or_none()
            if rec:
                return {
                    "total_decisions": rec.total_decisions,
                    "buy_count": rec.buy_count,
                    "sell_count": rec.sell_count,
                    "wait_count": rec.wait_count,
                    "reject_count": rec.reject_count,
                }
        return {
            "total_decisions": 0,
            "buy_count": 0,
            "sell_count": 0,
            "wait_count": 0,
            "reject_count": 0,
        }

    async def update_decision_statistics(self, recommendation: DecisionRecommendation) -> None:
        """Update or insert aggregated stats counters based on decision output."""
        async with self._database_manager.session() as session:
            result = await session.execute(select(DecisionStatisticsRecord).limit(1))
            rec = result.scalar_one_or_none()
            if not rec:
                rec = DecisionStatisticsRecord(
                    stat_id=uuid4(),
                    total_decisions=0,
                    buy_count=0,
                    sell_count=0,
                    wait_count=0,
                    reject_count=0,
                )
                session.add(rec)
            
            rec.total_decisions += 1
            if recommendation == DecisionRecommendation.BUY:
                rec.buy_count += 1
            elif recommendation == DecisionRecommendation.SELL:
                rec.sell_count += 1
            elif recommendation == DecisionRecommendation.WAIT:
                rec.wait_count += 1
            else:
                rec.reject_count += 1

            await session.commit()
