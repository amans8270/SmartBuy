"""Opportunity Repository for database persistence."""

from datetime import datetime, UTC
from uuid import UUID, uuid4
from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    TradeOpportunityRecord,
    OpportunityHistoryRecord,
    OpportunityEventRecord,
    OpportunityScoreRecord,
    OpportunityArchiveRecord,
)
from backend.app.modules.trade_opportunity.domain.entities import TradeOpportunity, ScoringMetrics
from backend.app.modules.trade_opportunity.domain.enums import OpportunityStatus


def _opp_from_record(rec: TradeOpportunityRecord) -> TradeOpportunity:
    return TradeOpportunity(
        opportunity_id=rec.opportunity_id,
        instrument=rec.instrument,
        option=rec.option,
        strategy=rec.strategy,
        score=rec.score,
        priority=rec.priority,
        status=OpportunityStatus(rec.status),
        market_regime=rec.market_regime,
        reason=rec.reason,
        created_at=rec.created_at,
    )


class OpportunityRepository:
    """Persistence boundary for Trade Opportunities, scoring factors, history trails, and archives."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get(self, opportunity_id: UUID) -> Optional[TradeOpportunity]:
        """Retrieve an opportunity candidate by ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeOpportunityRecord).where(TradeOpportunityRecord.opportunity_id == opportunity_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            return _opp_from_record(rec) if rec else None

    async def save(self, opp: TradeOpportunity) -> None:
        """Persist a new opportunity to the database."""
        async with self._database_manager.session() as session:
            rec = TradeOpportunityRecord(
                opportunity_id=opp.opportunity_id,
                instrument=opp.instrument,
                option=opp.option,
                strategy=opp.strategy,
                score=opp.score,
                priority=opp.priority,
                status=opp.status.value,
                market_regime=opp.market_regime,
                reason=opp.reason,
                created_at=opp.created_at,
            )
            session.add(rec)
            
            # Add initial history entry
            history = OpportunityHistoryRecord(
                history_id=uuid4(),
                opportunity_id=opp.opportunity_id,
                old_status="NONE",
                new_status=opp.status.value,
                timestamp=datetime.now(UTC),
            )
            session.add(history)
            await session.commit()

    async def update_status(self, opportunity_id: UUID, new_status: OpportunityStatus) -> None:
        """Update opportunity status and log the lifecycle transition in history."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeOpportunityRecord).where(TradeOpportunityRecord.opportunity_id == opportunity_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            if rec:
                old_status = rec.status
                await session.execute(
                    update(TradeOpportunityRecord)
                    .where(TradeOpportunityRecord.opportunity_id == opportunity_id)
                    .values(status=new_status.value)
                )
                
                history = OpportunityHistoryRecord(
                    history_id=uuid4(),
                    opportunity_id=opportunity_id,
                    old_status=old_status,
                    new_status=new_status.value,
                    timestamp=datetime.now(UTC),
                )
                session.add(history)
                await session.commit()

    async def list_active(self) -> List[TradeOpportunity]:
        """List all active (non-archived) opportunities."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeOpportunityRecord)
                .where(TradeOpportunityRecord.status != OpportunityStatus.ARCHIVED.value)
                .order_by(TradeOpportunityRecord.priority.asc(), TradeOpportunityRecord.score.desc())
            )
            return [_opp_from_record(r) for r in result.scalars().all()]

    async def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List historical evaluations history log."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeOpportunityRecord).order_by(TradeOpportunityRecord.created_at.desc()).limit(limit)
            )
            recs = result.scalars().all()
            return [
                {
                    "opportunity_id": str(r.opportunity_id),
                    "instrument": r.instrument,
                    "option": r.option,
                    "strategy": r.strategy,
                    "score": r.score,
                    "priority": r.priority,
                    "status": r.status,
                    "market_regime": r.market_regime,
                    "reason": r.reason,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in recs
            ]

    async def archive(self, opportunity_id: UUID) -> None:
        """Move an active opportunity to the archive table and mark status as ARCHIVED."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeOpportunityRecord).where(TradeOpportunityRecord.opportunity_id == opportunity_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            if rec:
                payload = {
                    "opportunity_id": str(rec.opportunity_id),
                    "instrument": rec.instrument,
                    "option": rec.option,
                    "strategy": rec.strategy,
                    "score": rec.score,
                    "priority": rec.priority,
                    "market_regime": rec.market_regime,
                    "reason": rec.reason,
                    "created_at": rec.created_at.isoformat() if rec.created_at else None,
                }
                
                archive_rec = OpportunityArchiveRecord(
                    archive_id=uuid4(),
                    opportunity_id=opportunity_id,
                    payload=payload,
                    archived_at=datetime.now(UTC),
                )
                session.add(archive_rec)
                
                # Update status
                rec.status = OpportunityStatus.ARCHIVED.value
                
                history = OpportunityHistoryRecord(
                    history_id=uuid4(),
                    opportunity_id=opportunity_id,
                    old_status=rec.status,
                    new_status=OpportunityStatus.ARCHIVED.value,
                    timestamp=datetime.now(UTC),
                )
                session.add(history)
                await session.commit()

    async def save_score(self, opportunity_id: UUID, metrics: ScoringMetrics) -> None:
        """Persist detailed scoring metrics for analysis auditing."""
        async with self._database_manager.session() as session:
            rec = OpportunityScoreRecord(
                score_id=uuid4(),
                opportunity_id=opportunity_id,
                strategy_alignment=metrics.strategy_alignment,
                market_quality=metrics.market_quality,
                trend_strength=metrics.trend_strength,
                liquidity=metrics.liquidity,
                option_flow=metrics.option_flow,
                volatility=metrics.volatility,
                volume_confirmation=metrics.volume_confirmation,
                structural_confirmation=metrics.structural_confirmation,
            )
            session.add(rec)
            await session.commit()

    async def save_event(self, event_type: str, payload: dict) -> None:
        """Audit Trade Opportunity Engine events in DB."""
        async with self._database_manager.session() as session:
            rec = OpportunityEventRecord(
                event_id=uuid4(),
                event_type=event_type,
                payload=payload,
                timestamp=datetime.now(UTC),
            )
            session.add(rec)
            await session.commit()
