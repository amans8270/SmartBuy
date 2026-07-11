"""Market regime repository."""

from datetime import datetime
from uuid import uuid4
from sqlalchemy import select
from typing import List, Optional

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    MarketRegimeRecord,
    RegimeHistoryRecord,
    RegimeConfidenceRecord,
    RegimeEventRecord,
    MarketQualityHistoryRecord,
)
from backend.app.modules.market_regime.domain.enums import MarketRegime
from backend.app.modules.market_regime.domain.entities import MarketRegimeResult


class RegimeRepository:
    """Persistence boundary for market regimes, supporting both current state and historical telemetry."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(
        self,
        symbol: str,
        timeframe: str,
        regime: MarketRegime,
        timestamp: datetime,
        metadata: dict | None = None,
    ) -> None:
        """Legacy save method preserved for backwards compatibility with the original RegimeDetector."""
        async with self._database_manager.session() as session:
            record = MarketRegimeRecord(
                regime_id=uuid4(),
                symbol=symbol.upper(),
                timeframe=timeframe.upper(),
                regime=regime.value,
                timestamp=timestamp,
                confidence=100.0,
                quality="B",
                risk="MEDIUM",
                trend_strength="NONE",
                momentum="NONE",
                liquidity="GOOD",
                metadata_=metadata or {},
            )
            session.add(record)
            await session.commit()

    async def save_result(self, result: MarketRegimeResult) -> None:
        """Persist a complete MarketRegimeResult structure."""
        async with self._database_manager.session() as session:
            record = MarketRegimeRecord(
                regime_id=uuid4(),
                symbol=result.symbol.upper(),
                timeframe=result.timeframe.upper(),
                regime=result.regime.value,
                timestamp=result.timestamp,
                confidence=result.confidence,
                quality=result.quality.value,
                risk=result.risk.value,
                trend_strength=result.trend_strength.value,
                momentum=result.trend_strength.value,  # Maps momentum to trend strength as a proxy in models
                liquidity=result.liquidity_grade.value,
                metadata_={
                    "avoid": result.avoid,
                    "recommended_strategies": result.recommended_strategies,
                },
            )
            session.add(record)
            await session.commit()

    async def save_transition(self, old_result: Optional[MarketRegimeResult], new_result: MarketRegimeResult) -> None:
        """Persist all telemetry tables on a detected transition."""
        async with self._database_manager.session() as session:
            # 1. Regime History
            history = RegimeHistoryRecord(
                history_id=uuid4(),
                symbol=new_result.symbol.upper(),
                timeframe=new_result.timeframe.upper(),
                old_regime=old_result.regime.value if old_result else "UNKNOWN",
                new_regime=new_result.regime.value,
                confidence=new_result.confidence,
                timestamp=new_result.timestamp,
            )
            session.add(history)

            # 2. Confidence Track
            conf = RegimeConfidenceRecord(
                confidence_id=uuid4(),
                symbol=new_result.symbol.upper(),
                timeframe=new_result.timeframe.upper(),
                confidence=new_result.confidence,
                timestamp=new_result.timestamp,
            )
            session.add(conf)

            # 3. Market Quality History
            qual = MarketQualityHistoryRecord(
                quality_id=uuid4(),
                symbol=new_result.symbol.upper(),
                timeframe=new_result.timeframe.upper(),
                score=new_result.market_quality_score,
                grade=new_result.quality.value,
                timestamp=new_result.timestamp,
            )
            session.add(qual)

            # 4. Event Audit Log
            event = RegimeEventRecord(
                event_id=uuid4(),
                symbol=new_result.symbol.upper(),
                timeframe=new_result.timeframe.upper(),
                event_type="RegimeChanged",
                payload={
                    "old_regime": old_result.regime.value if old_result else "UNKNOWN",
                    "new_regime": new_result.regime.value,
                    "confidence": new_result.confidence,
                },
                timestamp=new_result.timestamp,
            )
            session.add(event)

            await session.commit()

    async def get_latest(self, symbol: str, timeframe: str) -> Optional[MarketRegimeRecord]:
        """Return the latest regime record for a symbol and timeframe."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(MarketRegimeRecord)
                .where(
                    MarketRegimeRecord.symbol == symbol.upper(),
                    MarketRegimeRecord.timeframe == timeframe.upper(),
                )
                .order_by(MarketRegimeRecord.timestamp.desc())
                .limit(1)
            )
            return result.scalar_one_or_none()

    async def get_history(self, symbol: str, timeframe: str, limit: int = 100) -> List[RegimeHistoryRecord]:
        """Fetch historical transitions list."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(RegimeHistoryRecord)
                .where(
                    RegimeHistoryRecord.symbol == symbol.upper(),
                    RegimeHistoryRecord.timeframe == timeframe.upper(),
                )
                .order_by(RegimeHistoryRecord.timestamp.desc())
                .limit(limit)
            )
            return list(result.scalars().all())

    async def get_quality_history(self, symbol: str, timeframe: str, limit: int = 100) -> List[MarketQualityHistoryRecord]:
        """Fetch historical quality metrics list."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(MarketQualityHistoryRecord)
                .where(
                    MarketQualityHistoryRecord.symbol == symbol.upper(),
                    MarketQualityHistoryRecord.timeframe == timeframe.upper(),
                )
                .order_by(MarketQualityHistoryRecord.timestamp.desc())
                .limit(limit)
            )
            return list(result.scalars().all())
