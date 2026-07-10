"""Unit and integration tests for new Market Data Engine components."""

import asyncio
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4
from fastapi.testclient import TestClient
import pytest
from unittest.mock import MagicMock, AsyncMock

from backend.app.modules.market_data.domain.entities import (
    Tick,
    Candle,
    OptionChain,
    MarketSnapshot,
    Instrument,
)
from backend.app.modules.market_data.domain.enums import MarketStatus
from backend.app.modules.market_data.exceptions import InvalidTickException
from backend.app.modules.market_data.validators.market_validator import MarketValidator
from backend.app.modules.market_data.storage.persistence_service import PersistenceService
from backend.app.modules.market_data.cache.cache_manager import CacheManager
from backend.app.modules.market_data.builders.candle_builder import CandleBuilder
from backend.app.modules.market_data.builders.market_snapshot_builder import MarketSnapshotBuilder
from backend.app.modules.market_data.services.instrument_manager import InstrumentManager
from backend.app.modules.market_data.services.replay_manager import ReplayManager
from backend.app.modules.market_data.health.health_service import MarketDataHealthService
from backend.app.modules.market_data.publishers.market_publisher import MarketPublisher


# 1. Test MarketValidator
def test_market_validator() -> None:
    validator = MarketValidator()
    
    # Valid Tick
    t1 = Tick(
        symbol="NIFTY",
        price=24500.0,
        volume=10,
        timestamp=datetime(2026, 7, 10, 9, 30, 0, tzinfo=UTC),
    )
    assert validator.validate_tick(t1) is True

    # Duplicate Tick (should raise InvalidTickException)
    with pytest.raises(InvalidTickException, match="Duplicate tick detected"):
        validator.validate_tick(t1)

    # Out-of-order Tick (should raise InvalidTickException)
    t_old = Tick(
        symbol="NIFTY",
        price=24510.0,
        volume=15,
        timestamp=datetime(2026, 7, 10, 9, 29, 0, tzinfo=UTC),
    )
    with pytest.raises(InvalidTickException, match="Out of order tick received"):
        validator.validate_tick(t_old)

    # Invalid Price
    t_invalid_price = Tick.model_construct(
        instrument="NIFTY",
        ltp=-10.0,
        exchange="NSE",
        volume=10,
        timestamp=datetime(2026, 7, 10, 9, 31, 0, tzinfo=UTC),
    )
    with pytest.raises(InvalidTickException, match="Tick price must be positive"):
        validator.validate_tick(t_invalid_price)


# 2. Test CacheManager (Redis In-Memory Fallback)
@pytest.mark.anyio
async def test_cache_manager_fallback() -> None:
    # Pass a dummy redis manager that will raise exceptions, triggering memory fallback
    redis_mock = MagicMock()
    redis_mock.client = MagicMock()
    redis_mock.client.get = AsyncMock(side_effect=Exception("Redis Offline"))
    redis_mock.client.set = AsyncMock(side_effect=Exception("Redis Offline"))

    cache = CacheManager(redis_mock)
    tick = Tick(
        symbol="NIFTY",
        price=24500.0,
        volume=10,
        timestamp=datetime(2026, 7, 10, 9, 30, 0, tzinfo=UTC),
    )
    
    # Save (should fallback to memory cache without throwing exception)
    await cache.set_latest_tick(tick)
    
    # Retrieve
    retrieved = await cache.get_latest_tick("NIFTY")
    assert retrieved is not None
    assert retrieved.price == 24500.0
    assert retrieved.symbol == "NIFTY"


# 3. Test CandleBuilder Timeframe Aggregations
@pytest.mark.anyio
async def test_candle_builder_aggregation() -> None:
    persistence = MagicMock()
    persistence.save_candle = AsyncMock()
    cache = MagicMock()
    cache.set_latest_candle = AsyncMock()
    publisher = MagicMock()
    publisher.publish_candle_started = AsyncMock()
    publisher.publish_candle_updated = AsyncMock()
    publisher.publish_candle_closed = AsyncMock()

    builder = CandleBuilder(persistence, cache, publisher, timeframes=("1M",))

    t1 = Tick(symbol="NIFTY", price=24500.0, volume=10, timestamp=datetime(2026, 7, 10, 9, 30, 10, tzinfo=UTC))
    t2 = Tick(symbol="NIFTY", price=24600.0, volume=15, timestamp=datetime(2026, 7, 10, 9, 30, 45, tzinfo=UTC))
    t3 = Tick(symbol="NIFTY", price=24550.0, volume=20, timestamp=datetime(2026, 7, 10, 9, 31, 00, tzinfo=UTC))

    # T1 opens candle
    await builder.process_tick(t1)
    active = builder.get_active_candle("NIFTY", "1M")
    assert active is not None
    assert active.open == 24500.0
    assert active.volume == 10

    # T2 updates candle
    await builder.process_tick(t2)
    active = builder.get_active_candle("NIFTY", "1M")
    assert active.high == 24600.0
    assert active.volume == 25

    # T3 triggers closing of active candle and opens a new one
    await builder.process_tick(t3)
    assert persistence.save_candle.called
    assert publisher.publish_candle_closed.called
    assert publisher.publish_candle_started.called


# 4. Test InstrumentManager Expired Contracts Cleanup
@pytest.mark.anyio
async def test_instrument_manager_cleanup() -> None:
    persistence = MagicMock()
    persistence.delete_instrument = AsyncMock()
    cache = MagicMock()
    cache._redis.client = MagicMock()
    cache._redis.client.hdel = AsyncMock()
    
    inst1 = Instrument(token="T1", symbol="NIFTY", expiry=date(2026, 7, 1), lot_size=50, exchange="NSE", segment="DERIVATIVES")
    inst2 = Instrument(token="T2", symbol="NIFTY", expiry=date(2026, 7, 30), lot_size=50, exchange="NSE", segment="DERIVATIVES")
    
    persistence.get_all_instruments = AsyncMock(return_value=[inst1, inst2])

    manager = InstrumentManager(persistence, cache)
    removed = await manager.clean_expired_contracts(current_date=date(2026, 7, 10))
    
    assert removed == 1
    persistence.delete_instrument.assert_called_once_with("T1")


# 5. Test MarketSnapshotBuilder Assembles Correct Snapshots
@pytest.mark.anyio
async def test_snapshot_builder() -> None:
    persistence = MagicMock()
    persistence.get_candles = AsyncMock(return_value=[])
    persistence.get_latest_option_chain = AsyncMock(return_value=None)
    cache = MagicMock()
    cache.get_latest_option_chain = AsyncMock(return_value=None)
    candle_builder = MagicMock()
    candle_builder.get_active_candle = MagicMock(return_value=None)

    builder = MarketSnapshotBuilder(persistence, cache, candle_builder)
    snapshot = await builder.build_snapshot("NIFTY", 24500.0, MarketStatus.OPEN)

    assert isinstance(snapshot, MarketSnapshot)
    assert snapshot.symbol == "NIFTY"
    assert snapshot.current_price == 24500.0
    assert snapshot.market_status == MarketStatus.OPEN


# 6. Test MarketDataHealthService Audits Correctly
@pytest.mark.anyio
async def test_health_service() -> None:
    tick_proc = MagicMock()
    tick_proc.processed_count = 1000
    tick_proc.dropped_count = 5

    persistence = MagicMock()
    persistence._db.health = AsyncMock(return_value=MagicMock(status="healthy"))

    cache = MagicMock()
    cache._redis.health = AsyncMock(return_value=MagicMock(status="healthy"))

    started_at = datetime.now(UTC) - timedelta(hours=1)

    health_svc = MarketDataHealthService(tick_proc, persistence, cache, started_at)
    res = await health_svc.get_health_status()

    assert res["status"] == "HEALTHY"
    assert res["metrics"]["ticks_processed"] == 1000
    assert res["metrics"]["ticks_dropped"] == 5
    assert res["dependencies"]["redis_cache_healthy"] is True
    assert res["dependencies"]["postgres_db_healthy"] is True
