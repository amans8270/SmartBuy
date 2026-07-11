"""Strategy repository for database persistence."""

from datetime import datetime
from uuid import UUID, uuid4
from typing import List, Optional, Any, Dict
from pydantic import TypeAdapter
from sqlalchemy import select, update, delete

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    StrategyRecord,
    StrategySignalRecord,
    StrategyRegistryRecord,
    StrategyVersionRecord,
    StrategyConfigurationRecord,
    StrategyEvaluationRecord,
    StrategyRankingRecord,
    StrategyEventRecord,
)
from backend.app.modules.strategy_engine.domain.conditions import ConditionType
from backend.app.modules.strategy_engine.domain.entities import Strategy, StrategyEvaluationResult, StrategyRanking
from backend.app.modules.strategy_engine.domain.enums import StrategyStatus, TradingSession

conditions_adapter = TypeAdapter(list[ConditionType])
sessions_adapter = TypeAdapter(list[TradingSession])


def _strategy_from_record(rec: StrategyRecord) -> Strategy:
    return Strategy(
        strategy_id=rec.strategy_id,
        name=rec.name,
        description=rec.description,
        enabled=rec.enabled,
        entry_conditions=conditions_adapter.validate_python(rec.entry_conditions),
        priority=rec.priority,
        status=StrategyStatus.ENABLED if rec.enabled else StrategyStatus.DISABLED,
    )


def _strategy_from_registry_record(rec: StrategyRegistryRecord) -> Strategy:
    return Strategy(
        strategy_id=rec.strategy_id,
        name=rec.name,
        version=rec.version,
        description=rec.description,
        supported_instruments=rec.supported_instruments,
        supported_timeframes=rec.supported_timeframes,
        supported_market_regimes=rec.supported_market_regimes,
        entry_conditions=conditions_adapter.validate_python(rec.entry_conditions),
        exit_conditions=conditions_adapter.validate_python(rec.exit_conditions),
        min_market_quality=rec.min_market_quality,
        min_confidence=rec.min_confidence,
        min_liquidity=rec.min_liquidity,
        min_trend_strength=rec.min_trend_strength,
        allowed_sessions=sessions_adapter.validate_python(rec.allowed_sessions),
        risk_profile=rec.risk_profile,
        priority=rec.priority,
        status=StrategyStatus(rec.status),
        configuration_version=rec.configuration_version,
    )


class StrategyRepository:
    """Persistence boundary for trading strategies, configurations, evaluations, and signals."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    # ── Legacy Methods ────────────────────────────────────────────────────────

    async def get(self, strategy_id: UUID) -> Optional[Strategy]:
        """Retrieve a legacy strategy definition by ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyRecord).where(StrategyRecord.strategy_id == strategy_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            return _strategy_from_record(rec) if rec else None

    async def save(self, strategy: Strategy) -> None:
        """Persist a strategy to the legacy strategies table and also to registry (to keep in sync)."""
        async with self._database_manager.session() as session:
            # 1. Legacy save
            result = await session.execute(
                select(StrategyRecord).where(StrategyRecord.strategy_id == strategy.strategy_id).limit(1)
            )
            record = result.scalar_one_or_none()
            serializable_conditions = [c.model_dump() for c in strategy.entry_conditions]
            enabled_val = (strategy.status == StrategyStatus.ENABLED)
            
            if record:
                await session.execute(
                    update(StrategyRecord)
                    .where(StrategyRecord.strategy_id == strategy.strategy_id)
                    .values(
                        name=strategy.name,
                        description=strategy.description,
                        enabled=enabled_val,
                        entry_conditions=serializable_conditions,
                        priority=strategy.priority,
                    )
                )
            else:
                record = StrategyRecord(
                    strategy_id=strategy.strategy_id,
                    name=strategy.name,
                    description=strategy.description,
                    enabled=enabled_val,
                    entry_conditions=serializable_conditions,
                    priority=strategy.priority,
                )
                session.add(record)

            # 2. Registry Save (advanced metadata support)
            reg_result = await session.execute(
                select(StrategyRegistryRecord).where(StrategyRegistryRecord.strategy_id == strategy.strategy_id).limit(1)
            )
            reg_record = reg_result.scalar_one_or_none()

            serializable_exits = [c.model_dump() for c in strategy.exit_conditions]
            allowed_sessions_list = [s.value for s in strategy.allowed_sessions]

            if reg_record:
                await session.execute(
                    update(StrategyRegistryRecord)
                    .where(StrategyRegistryRecord.strategy_id == strategy.strategy_id)
                    .values(
                        name=strategy.name,
                        version=strategy.version,
                        description=strategy.description,
                        supported_instruments=strategy.supported_instruments,
                        supported_timeframes=strategy.supported_timeframes,
                        supported_market_regimes=strategy.supported_market_regimes,
                        entry_conditions=serializable_conditions,
                        exit_conditions=serializable_exits,
                        min_market_quality=strategy.min_market_quality,
                        min_confidence=strategy.min_confidence,
                        min_liquidity=strategy.min_liquidity,
                        min_trend_strength=strategy.min_trend_strength,
                        allowed_sessions=allowed_sessions_list,
                        risk_profile=strategy.risk_profile,
                        priority=strategy.priority,
                        status=strategy.status.value,
                        configuration_version=strategy.configuration_version,
                        updated_at=datetime.utcnow(),
                    )
                )
            else:
                reg_record = StrategyRegistryRecord(
                    strategy_id=strategy.strategy_id,
                    name=strategy.name,
                    version=strategy.version,
                    description=strategy.description,
                    supported_instruments=strategy.supported_instruments,
                    supported_timeframes=strategy.supported_timeframes,
                    supported_market_regimes=strategy.supported_market_regimes,
                    entry_conditions=serializable_conditions,
                    exit_conditions=serializable_exits,
                    min_market_quality=strategy.min_market_quality,
                    min_confidence=strategy.min_confidence,
                    min_liquidity=strategy.min_liquidity,
                    min_trend_strength=strategy.min_trend_strength,
                    allowed_sessions=allowed_sessions_list,
                    risk_profile=strategy.risk_profile,
                    priority=strategy.priority,
                    status=strategy.status.value,
                    configuration_version=strategy.configuration_version,
                )
                session.add(reg_record)

            await session.commit()

    async def delete(self, strategy_id: UUID) -> None:
        """Soft delete/disable a strategy in both tables."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(StrategyRecord)
                .where(StrategyRecord.strategy_id == strategy_id)
                .values(enabled=False)
            )
            await session.execute(
                update(StrategyRegistryRecord)
                .where(StrategyRegistryRecord.strategy_id == strategy_id)
                .values(status="DISABLED")
            )
            await session.commit()

    async def list_all(self) -> List[Strategy]:
        """List all strategies from registry table, ordered by priority."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyRegistryRecord).order_by(StrategyRegistryRecord.priority.asc())
            )
            recs = result.scalars().all()
            if not recs:
                # Fallback to legacy strategies table if registry is empty
                legacy_result = await session.execute(
                    select(StrategyRecord).order_by(StrategyRecord.priority.asc())
                )
                return [_strategy_from_record(r) for r in legacy_result.scalars().all()]
            return [_strategy_from_registry_record(r) for r in recs]

    async def save_signal(
        self,
        signal_id: UUID,
        strategy_id: UUID,
        symbol: str,
        timeframe: str,
        snapshot: dict,
        triggered_at: datetime,
    ) -> None:
        """Log a triggered strategy signal."""
        async with self._database_manager.session() as session:
            record = StrategySignalRecord(
                signal_id=signal_id,
                strategy_id=strategy_id,
                symbol=symbol,
                timeframe=timeframe,
                snapshot=snapshot,
                triggered_at=triggered_at,
            )
            session.add(record)
            await session.commit()

    async def get_signals_in_range(self, start: datetime, end: datetime) -> List[dict]:
        """Retrieve triggered signals logs history in date range."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategySignalRecord)
                .where(
                    StrategySignalRecord.triggered_at >= start,
                    StrategySignalRecord.triggered_at <= end,
                )
                .order_by(StrategySignalRecord.triggered_at.desc())
            )
            records = result.scalars().all()
            return [
                {
                    "signal_id": str(r.signal_id),
                    "strategy_id": str(r.strategy_id),
                    "symbol": r.symbol,
                    "timeframe": r.timeframe,
                    "snapshot": r.snapshot,
                    "triggered_at": r.triggered_at.isoformat() if r.triggered_at else None,
                }
                for r in records
            ]

    # ── Advanced Strategy Intelligence Methods ────────────────────────────────

    async def save_evaluation(self, res: StrategyEvaluationResult) -> None:
        """Persist a single strategy eligibility check telemetry."""
        async with self._database_manager.session() as session:
            rec = StrategyEvaluationRecord(
                evaluation_id=uuid4(),
                strategy_id=res.strategy_id,
                strategy_name=res.strategy_name,
                eligible=res.eligible,
                score=res.score,
                reasons=res.reasons,
                timestamp=res.timestamp,
            )
            session.add(rec)
            await session.commit()

    async def save_ranking(self, rankings: List[StrategyRanking], timestamp: datetime) -> None:
        """Persist the complete ranked strategy snapshot list."""
        async with self._database_manager.session() as session:
            rec = StrategyRankingRecord(
                ranking_id=uuid4(),
                rankings=[{
                    "strategy_id": str(r.strategy_id),
                    "strategy_name": r.strategy,
                    "score": r.score,
                    "priority": r.priority,
                } for r in rankings],
                timestamp=timestamp,
            )
            session.add(rec)
            await session.commit()

    async def get_latest_ranking(self) -> Optional[StrategyRankingRecord]:
        """Fetch the most recent ranked strategy snapshot."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyRankingRecord).order_by(StrategyRankingRecord.timestamp.desc()).limit(1)
            )
            return result.scalar_one_or_none()

    async def save_event(self, event_type: str, payload: dict, timestamp: datetime) -> None:
        """Audit Strategy Intelligence Engine event in DB."""
        async with self._database_manager.session() as session:
            rec = StrategyEventRecord(
                event_id=uuid4(),
                event_type=event_type,
                payload=payload,
                timestamp=timestamp,
            )
            session.add(rec)
            await session.commit()

    async def get_events_history(self, limit: int = 50) -> List[StrategyEventRecord]:
        """Get strategy engine audit log history."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyEventRecord).order_by(StrategyEventRecord.timestamp.desc()).limit(limit)
            )
            return list(result.scalars().all())

    async def get_evaluations_history(self, strategy_id: UUID, limit: int = 50) -> List[StrategyEvaluationRecord]:
        """Get evaluations list for a specific strategy."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyEvaluationRecord)
                .where(StrategyEvaluationRecord.strategy_id == strategy_id)
                .order_by(StrategyEvaluationRecord.timestamp.desc())
                .limit(limit)
            )
            return list(result.scalars().all())
