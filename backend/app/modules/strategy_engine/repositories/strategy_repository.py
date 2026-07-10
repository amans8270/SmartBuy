"""Strategy repository for database persistence."""

from datetime import datetime
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import select, update, delete

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import StrategyRecord, StrategySignalRecord
from backend.app.modules.strategy_engine.domain.conditions import ConditionType
from backend.app.modules.strategy_engine.domain.entities import Strategy

# Type adapter for list of polymorphic conditions
conditions_adapter = TypeAdapter(list[ConditionType])


def _strategy_from_record(rec: StrategyRecord) -> Strategy:
    return Strategy(
        strategy_id=rec.strategy_id,
        name=rec.name,
        description=rec.description,
        enabled=rec.enabled,
        entry_conditions=conditions_adapter.validate_python(rec.entry_conditions),
        priority=rec.priority,
    )


class StrategyRepository:
    """Persistence boundary for trading strategies and triggered audit logs."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get(self, strategy_id: UUID) -> Strategy | None:
        """Retrieve a strategy by ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyRecord).where(StrategyRecord.strategy_id == strategy_id).limit(1)
            )
            rec = result.scalar_one_or_none()
            return _strategy_from_record(rec) if rec else None

    async def save(self, strategy: Strategy) -> None:
        """Persist a new strategy or update its fields."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyRecord)
                .where(StrategyRecord.strategy_id == strategy.strategy_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()

            serializable_conditions = [c.model_dump() for c in strategy.entry_conditions]

            if record:
                await session.execute(
                    update(StrategyRecord)
                    .where(StrategyRecord.strategy_id == strategy.strategy_id)
                    .values(
                        name=strategy.name,
                        description=strategy.description,
                        enabled=strategy.enabled,
                        entry_conditions=serializable_conditions,
                        priority=strategy.priority,
                    )
                )
            else:
                record = StrategyRecord(
                    strategy_id=strategy.strategy_id,
                    name=strategy.name,
                    description=strategy.description,
                    enabled=strategy.enabled,
                    entry_conditions=serializable_conditions,
                    priority=strategy.priority,
                )
                session.add(record)
            await session.commit()

    async def delete(self, strategy_id: UUID) -> None:
        """Soft delete/disable or hard delete a strategy."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(StrategyRecord)
                .where(StrategyRecord.strategy_id == strategy_id)
                .values(enabled=False)
            )
            await session.commit()

    async def list_all(self) -> list[Strategy]:
        """List all strategies ordered by priority."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StrategyRecord).order_by(StrategyRecord.priority.asc())
            )
            return [_strategy_from_record(r) for r in result.scalars().all()]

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

    async def get_signals_in_range(self, start: datetime, end: datetime) -> list[dict]:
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
