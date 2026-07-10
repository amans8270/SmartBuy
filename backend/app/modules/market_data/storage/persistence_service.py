"""Database persistence service for Market Data Engine."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4
import structlog
from sqlalchemy import select, delete
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    CandleRecord,
    TickRecord,
    OptionChainRecord,
    MarketSnapshotRecord,
    InstrumentRecord,
    MarketEventRecord,
)
from backend.app.modules.market_data.domain.entities import (
    Tick,
    Candle,
    OptionChain,
    OptionData,
    MarketSnapshot,
    Instrument,
)
from backend.app.modules.market_data.exceptions import StorageException

logger = structlog.get_logger(__name__)


class PersistenceService:
    """Manages transactional saves, updates and fetches for all database market schemas."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._db = database_manager

    async def save_tick(self, tick: Tick) -> str:
        """Persist a single normalized tick to the database."""
        tick_id = str(uuid4())
        try:
            async with self._db.session() as session:
                record = TickRecord(
                    tick_id=tick_id,
                    symbol=tick.instrument,
                    price=tick.ltp,
                    volume=tick.volume,
                    oi=tick.oi,
                    bid=tick.bid,
                    ask=tick.ask,
                    bid_quantity=tick.bid_quantity,
                    ask_quantity=tick.ask_quantity,
                    atp=tick.atp,
                    exchange=tick.exchange,
                    timestamp=tick.timestamp,
                )
                session.add(record)
                await session.commit()
            return tick_id
        except Exception as ex:
            logger.error("db_tick_save_failed", error=str(ex), tick=tick)
            raise StorageException(f"Failed to save tick: {ex}") from ex

    async def save_ticks(self, ticks: list[Tick]) -> list[str]:
        """Bulk persist ticks to the database."""
        ids = []
        try:
            async with self._db.session() as session:
                for tick in ticks:
                    tick_id = str(uuid4())
                    ids.append(tick_id)
                    record = TickRecord(
                        tick_id=tick_id,
                        symbol=tick.instrument,
                        price=tick.ltp,
                        volume=tick.volume,
                        oi=tick.oi,
                        bid=tick.bid,
                        ask=tick.ask,
                        bid_quantity=tick.bid_quantity,
                        ask_quantity=tick.ask_quantity,
                        atp=tick.atp,
                        exchange=tick.exchange,
                        timestamp=tick.timestamp,
                    )
                    session.add(record)
                await session.commit()
            return ids
        except Exception as ex:
            logger.error("db_ticks_bulk_save_failed", error=str(ex), count=len(ticks))
            raise StorageException(f"Failed to bulk save ticks: {ex}") from ex

    async def save_candle(self, candle: Candle) -> None:
        """Persist or update a timeframe candle."""
        try:
            async with self._db.session() as session:
                # Find if candle already exists to update or insert (upsert-like behavior)
                stmt = select(CandleRecord).where(
                    CandleRecord.symbol == candle.instrument,
                    CandleRecord.timeframe == candle.timeframe,
                    CandleRecord.timestamp == candle.timestamp,
                )
                res = await session.execute(stmt)
                record = res.scalar_one_or_none()

                if record:
                    record.open = candle.open
                    record.high = candle.high
                    record.low = candle.low
                    record.close = candle.close
                    record.volume = candle.volume
                    record.oi = candle.oi
                else:
                    record = CandleRecord(
                        candle_id=uuid4(),
                        symbol=candle.instrument,
                        timeframe=candle.timeframe,
                        open=candle.open,
                        high=candle.high,
                        low=candle.low,
                        close=candle.close,
                        volume=candle.volume,
                        oi=candle.oi,
                        timestamp=candle.timestamp,
                    )
                    session.add(record)
                await session.commit()
        except Exception as ex:
            logger.error("db_candle_save_failed", error=str(ex), candle=candle)
            raise StorageException(f"Failed to save candle: {ex}") from ex

    async def save_option_chain(self, option_chain: OptionChain) -> None:
        """Persist processed option chain snapshot."""
        try:
            # Map Pydantic option chain back to data dictionary for JSONB column
            raw_data = option_chain.model_dump(mode="json")
            async with self._db.session() as session:
                record = OptionChainRecord(
                    option_chain_id=uuid4(),
                    symbol=option_chain.symbol,
                    snapshot_timestamp=option_chain.snapshot_timestamp,
                    data=raw_data,
                )
                session.add(record)
                await session.commit()
        except Exception as ex:
            logger.error("db_option_chain_save_failed", error=str(ex), symbol=option_chain.symbol)
            raise StorageException(f"Failed to save option chain: {ex}") from ex

    async def save_market_snapshot(self, snapshot: MarketSnapshot) -> None:
        """Persist immutable unified market snapshot."""
        try:
            raw_data = snapshot.model_dump(mode="json")
            async with self._db.session() as session:
                record = MarketSnapshotRecord(
                    market_snapshot_id=uuid4(),
                    symbol=snapshot.symbol,
                    snapshot_timestamp=snapshot.timestamp,
                    data=raw_data,
                    replay_flag=snapshot.replay_flag,
                )
                session.add(record)
                await session.commit()
        except Exception as ex:
            logger.error("db_snapshot_save_failed", error=str(ex), symbol=snapshot.symbol)
            raise StorageException(f"Failed to save snapshot: {ex}") from ex

    async def save_instrument(self, instrument: Instrument) -> None:
        """Persist or update instrument details."""
        try:
            async with self._db.session() as session:
                stmt = select(InstrumentRecord).where(InstrumentRecord.token == instrument.token)
                res = await session.execute(stmt)
                record = res.scalar_one_or_none()

                if record:
                    record.symbol = instrument.symbol
                    record.expiry = instrument.expiry
                    record.strike = instrument.strike
                    record.option_type = instrument.option_type
                    record.lot_size = instrument.lot_size
                    record.exchange = instrument.exchange
                    record.segment = instrument.segment
                else:
                    record = InstrumentRecord(
                        instrument_id=uuid4(),
                        token=instrument.token,
                        symbol=instrument.symbol,
                        expiry=instrument.expiry,
                        strike=instrument.strike,
                        option_type=instrument.option_type,
                        lot_size=instrument.lot_size,
                        exchange=instrument.exchange,
                        segment=instrument.segment,
                    )
                    session.add(record)
                await session.commit()
        except Exception as ex:
            logger.error("db_instrument_save_failed", error=str(ex), token=instrument.token)
            raise StorageException(f"Failed to save instrument: {ex}") from ex

    async def save_market_event(self, event_type: str, payload: dict[str, Any]) -> None:
        """Store auditable market event record."""
        try:
            async with self._db.session() as session:
                record = MarketEventRecord(
                    market_event_id=uuid4(),
                    event_type=event_type,
                    payload=payload,
                )
                session.add(record)
                await session.commit()
        except Exception as ex:
            logger.error("db_market_event_save_failed", error=str(ex), type=event_type)

    async def get_candles(self, symbol: str, timeframe: str, limit: int = 100) -> list[Candle]:
        """Fetch historical candles in ascending timestamp order."""
        try:
            async with self._db.session() as session:
                stmt = (
                    select(CandleRecord)
                    .where(
                        CandleRecord.symbol == symbol.upper(),
                        CandleRecord.timeframe == timeframe.upper(),
                    )
                    .order_by(CandleRecord.timestamp.desc())
                    .limit(limit)
                )
                res = await session.execute(stmt)
                records = res.scalars().all()
                
                # Convert back to domain models and sort ascending
                candles = [
                    Candle(
                        instrument=r.symbol,
                        timeframe=r.timeframe,
                        open=r.open,
                        high=r.high,
                        low=r.low,
                        close=r.close,
                        volume=r.volume,
                        oi=r.oi,
                        timestamp=r.timestamp,
                    )
                    for r in records
                ]
                candles.reverse()
                return candles
        except Exception as ex:
            logger.error("db_get_candles_failed", error=str(ex), symbol=symbol)
            return []

    async def get_latest_option_chain(self, symbol: str) -> OptionChain | None:
        """Retrieve the latest option chain snapshot."""
        try:
            async with self._db.session() as session:
                stmt = (
                    select(OptionChainRecord)
                    .where(OptionChainRecord.symbol == symbol.upper())
                    .order_by(OptionChainRecord.snapshot_timestamp.desc())
                    .limit(1)
                )
                res = await session.execute(stmt)
                record = res.scalar_one_or_none()
                if record:
                    # Parse JSON data back into Pydantic model
                    return OptionChain.model_validate(record.data)
                return None
        except Exception as ex:
            logger.error("db_get_option_chain_failed", error=str(ex), symbol=symbol)
            return None

    async def get_latest_snapshot(self, symbol: str) -> MarketSnapshot | None:
        """Retrieve the latest unified snapshot."""
        try:
            async with self._db.session() as session:
                stmt = (
                    select(MarketSnapshotRecord)
                    .where(MarketSnapshotRecord.symbol == symbol.upper())
                    .order_by(MarketSnapshotRecord.snapshot_timestamp.desc())
                    .limit(1)
                )
                res = await session.execute(stmt)
                record = res.scalar_one_or_none()
                if record:
                    return MarketSnapshot.model_validate(record.data)
                return None
        except Exception as ex:
            logger.error("db_get_snapshot_failed", error=str(ex), symbol=symbol)
            return None

    async def get_all_instruments(self) -> list[Instrument]:
        """Fetch all active instruments."""
        try:
            async with self._db.session() as session:
                stmt = select(InstrumentRecord)
                res = await session.execute(stmt)
                records = res.scalars().all()
                return [
                    Instrument(
                        token=r.token,
                        symbol=r.symbol,
                        expiry=r.expiry,
                        strike=r.strike,
                        option_type=r.option_type,
                        lot_size=r.lot_size,
                        exchange=r.exchange,
                        segment=r.segment,
                    )
                    for r in records
                ]
        except Exception as ex:
            logger.error("db_get_all_instruments_failed", error=str(ex))
            return []

    async def delete_instrument(self, token: str) -> bool:
        """Delete an instrument definition by token."""
        try:
            async with self._db.session() as session:
                stmt = delete(InstrumentRecord).where(InstrumentRecord.token == token)
                await session.execute(stmt)
                await session.commit()
            return True
        except Exception as ex:
            logger.error("db_delete_instrument_failed", error=str(ex), token=token)
            return False
