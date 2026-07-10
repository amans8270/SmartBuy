"""Market regime repository."""

from datetime import datetime
from uuid import uuid4
from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import MarketRegimeRecord
from backend.app.modules.market_regime.domain.enums import MarketRegime


class RegimeRepository:
    """Persistence boundary for market regimes."""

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
        """Persist a market regime record."""
        async with self._database_manager.session() as session:
            session.add(
                MarketRegimeRecord(
                    regime_id=uuid4(),
                    symbol=symbol.upper(),
                    timeframe=timeframe.upper(),
                    regime=regime.value,
                    timestamp=timestamp,
                    metadata_=metadata or {},
                )
            )
            await session.commit()

    async def get_latest(self, symbol: str, timeframe: str) -> MarketRegimeRecord | None:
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
