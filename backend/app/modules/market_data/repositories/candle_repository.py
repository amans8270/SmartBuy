"""Candle repository."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import CandleRecord
from backend.app.modules.market_data.domain.entities import Candle


class CandleRepository:
    """Persistence boundary for OHLCV candles."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, candle: Candle) -> None:
        """Persist a candle."""

        async with self._database_manager.session() as session:
            session.add(
                CandleRecord(
                    candle_id=uuid4(),
                    symbol=candle.symbol,
                    timeframe=candle.timeframe,
                    open=candle.open,
                    high=candle.high,
                    low=candle.low,
                    close=candle.close,
                    volume=candle.volume,
                    oi=candle.oi,
                    timestamp=candle.timestamp,
                ),
            )
            await session.commit()

    async def get_latest(self, symbol: str, timeframe: str) -> Candle | None:
        """Return the latest candle for a symbol and timeframe."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(CandleRecord)
                .where(
                    CandleRecord.symbol == symbol.upper(),
                    CandleRecord.timeframe == timeframe.upper(),
                )
                .order_by(CandleRecord.timestamp.desc())
                .limit(1),
            )
            record = result.scalar_one_or_none()
            return _candle_from_record(record) if record else None

    async def get_recent(self, symbol: str, timeframe: str, count: int) -> list[Candle]:
        """Return recent candles in ascending timestamp order."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(CandleRecord)
                .where(
                    CandleRecord.symbol == symbol.upper(),
                    CandleRecord.timeframe == timeframe.upper(),
                )
                .order_by(CandleRecord.timestamp.desc())
                .limit(count),
            )
            candles = [_candle_from_record(record) for record in result.scalars()]
            return list(reversed(candles))

    async def get_history(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> list[Candle]:
        """Return candles in an inclusive time range."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(CandleRecord)
                .where(
                    CandleRecord.symbol == symbol.upper(),
                    CandleRecord.timeframe == timeframe.upper(),
                    CandleRecord.timestamp >= start,
                    CandleRecord.timestamp <= end,
                )
                .order_by(CandleRecord.timestamp.asc()),
            )
            return [_candle_from_record(record) for record in result.scalars()]


def _candle_from_record(record: CandleRecord) -> Candle:
    return Candle(
        symbol=record.symbol,
        timeframe=record.timeframe,
        open=record.open,
        high=record.high,
        low=record.low,
        close=record.close,
        volume=record.volume,
        oi=record.oi,
        timestamp=record.timestamp,
    )
