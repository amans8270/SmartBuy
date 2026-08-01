"""Unit tests for the Market Data Engine."""

from datetime import UTC, date, datetime, time, timezone
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient
import pytest

from backend.app.core.config.settings import Settings
from backend.app.core.database.models import CandleRecord, OptionChainRecord, TickRecord
from backend.app.core.dependency_injection.container import Container
from backend.app.modules.market_data.api.schemas import LivePriceResponse, MarketStatusResponse
from backend.app.modules.market_data.domain.entities import Candle, OptionChainData, Tick
from backend.app.modules.market_data.domain.enums import MarketStatus
from backend.app.modules.market_data.integrations.mock_feed import MockMarketFeed
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.modules.market_data.repositories.option_chain_repository import (
    OptionChainRepository,
)
from backend.app.modules.market_data.repositories.tick_repository import TickRepository
from backend.app.modules.market_data.services.candle_builder import CandleBuilder
from backend.app.modules.market_data.services.market_data_service import MarketDataService
from backend.app.modules.market_data.services.market_session_service import MarketSessionService
from backend.app.modules.market_data.services.option_chain_processor import OptionChainProcessor
from backend.app.modules.market_data.services.tick_processor import TickProcessor


@pytest.fixture
def fake_db() -> tuple[MagicMock, MagicMock]:
    session = FakeSession()
    manager = FakeDatabaseManager(session)
    return manager, session


async def test_tick_repository(fake_db: tuple) -> None:
    manager, session = fake_db
    repo = TickRepository(manager)

    tick = Tick(
        symbol="NIFTY",
        price=24500.0,
        volume=100,
        timestamp=datetime.now(UTC),
    )

    await repo.save(tick)
    assert len(session.added) == 1
    assert isinstance(session.added[0], TickRecord)

    session.records = [session.added[0]]
    latest = await repo.get_latest("NIFTY")
    assert latest.price == 24500.0


async def test_candle_repository(fake_db: tuple) -> None:
    manager, session = fake_db
    repo = CandleRepository(manager)

    candle = Candle(
        symbol="NIFTY",
        timeframe="1M",
        open=24500.0,
        high=24600.0,
        low=24400.0,
        close=24550.0,
        volume=5000,
        timestamp=datetime.now(UTC),
    )

    await repo.save(candle)
    assert len(session.added) == 1
    assert isinstance(session.added[0], CandleRecord)

    session.records = [session.added[0]]
    latest = await repo.get_latest("NIFTY", "1M")
    assert latest.close == 24550.0

    recent = await repo.get_recent("NIFTY", "1M", 10)
    assert len(recent) == 1

    history = await repo.get_history(
        "NIFTY", "1M", datetime.now(UTC) - timedelta_ref(days=1), datetime.now(UTC)
    )
    assert len(history) == 1


async def test_option_chain_repository(fake_db: tuple) -> None:
    manager, session = fake_db
    repo = OptionChainRepository(manager)

    chain = OptionChainData(
        symbol="NIFTY",
        expiry=date(2026, 7, 10),
        strike_prices=[24000.0, 24100.0],
        calls=[],
        puts=[],
        snapshot_timestamp=datetime.now(UTC),
        underlying_price=24050.0,
        pcr=1.0,
        atm_strike=24000.0,
    )

    await repo.save(chain)
    assert len(session.added) == 1
    assert isinstance(session.added[0], OptionChainRecord)

    session.records = [session.added[0]]
    latest = await repo.get_latest("NIFTY")
    assert latest.underlying_price == 24050.0


async def test_tick_processor() -> None:
    validator = MagicMock()
    persistence = MagicMock()
    persistence.save_tick = AsyncMock(return_value="fake-tick-id")
    cache = MagicMock()
    cache.set_latest_tick = AsyncMock()
    publisher = MagicMock()
    publisher.publish_tick_processed = AsyncMock()
    publisher.publish_tick_stored = AsyncMock()
    candle_builder = MagicMock()
    candle_builder.process_tick = AsyncMock()

    proc = TickProcessor(
        validator=validator,
        persistence_service=persistence,
        cache_manager=cache,
        publisher=publisher,
        candle_builder=candle_builder,
    )
    tick = Tick(
        symbol="NIFTY",
        price=24500.0,
        volume=100,
        timestamp=datetime.now(UTC),
    )

    await proc.process_tick(tick)
    assert persistence.save_tick.called
    assert cache.set_latest_tick.called
    assert publisher.publish_tick_processed.called
    assert publisher.publish_tick_stored.called
    assert candle_builder.process_tick.called


async def test_option_chain_processor() -> None:
    persistence = MagicMock()
    persistence.save_option_chain = AsyncMock()
    cache = MagicMock()
    cache.set_latest_option_chain = AsyncMock()
    publisher = MagicMock()
    publisher.publish_option_chain_updated = AsyncMock()

    proc = OptionChainProcessor(
        persistence_service=persistence,
        cache_manager=cache,
        publisher=publisher,
    )
    calls = [
        {"strike": 24000.0, "ce_price": 120.0, "ce_oi": 500, "ce_volume": 100, "iv": 0.15}
    ]
    puts = [
        {"strike": 24000.0, "pe_price": 110.0, "pe_oi": 600, "pe_volume": 120, "iv": 0.15}
    ]

    res = await proc.process_option_chain(
        symbol="NIFTY",
        expiry=date(2026, 7, 10),
        underlying_price=24000.0,
        calls_raw=calls,
        puts_raw=puts,
        snapshot_timestamp=datetime.now(UTC),
    )

    assert res.pcr == 1.2
    assert res.calls[0].delta is not None
    assert persistence.save_option_chain.called
    assert cache.set_latest_option_chain.called
    assert publisher.publish_option_chain_updated.called


async def test_market_session_service(fake_db: tuple) -> None:
    manager, session = fake_db
    publisher = MagicMock()
    publisher.publish = AsyncMock()

    srv = MarketSessionService(manager, publisher)

    # Test open session
    await srv.open_market(date(2026, 7, 10), datetime.now(UTC))
    assert srv.current_status == MarketStatus.OPEN
    assert len(session.added) == 1
    assert publisher.publish.called

    # Test close session
    await srv.close_market(date(2026, 7, 10), datetime.now(UTC))
    assert srv.current_status == MarketStatus.CLOSED

    # Test window validation
    # 09:30 IST is 04:00 UTC
    assert srv.validate_trading_window(datetime(2026, 7, 10, 4, 0, tzinfo=UTC)) is True
    # 11:00 IST is 05:30 UTC
    assert srv.validate_trading_window(datetime(2026, 7, 10, 5, 30, tzinfo=UTC)) is False


async def test_mock_feed() -> None:
    feed = MockMarketFeed()
    tick_cb = AsyncMock()
    feed.register_tick_handler(tick_cb)

    await feed.subscribe_symbols(["NIFTY"])
    await feed.start()
    # Let generator loop tick
    await asyncio_ref().sleep(1.2)
    await feed.stop()

    assert tick_cb.called
async def test_candle_builder() -> None:
    persistence = MagicMock()
    persistence.save_candle = AsyncMock()
    cache = MagicMock()
    cache.set_latest_candle = AsyncMock()
    publisher = MagicMock()
    publisher.publish_candle_started = AsyncMock()
    publisher.publish_candle_updated = AsyncMock()
    publisher.publish_candle_closed = AsyncMock()

    builder = CandleBuilder(
        persistence_service=persistence,
        cache_manager=cache,
        publisher=publisher,
    )
    t1 = Tick(symbol="NIFTY", price=24500.0, volume=100, timestamp=datetime(2026, 7, 10, 9, 30, 0, tzinfo=UTC))
    t2 = Tick(symbol="NIFTY", price=24600.0, volume=200, timestamp=datetime(2026, 7, 10, 9, 30, 30, tzinfo=UTC))
    t3 = Tick(symbol="NIFTY", price=24550.0, volume=300, timestamp=datetime(2026, 7, 10, 9, 31, 0, tzinfo=UTC))

    await builder.process_tick(t1)
    await builder.process_tick(t2)
    assert builder.get_active_candle("NIFTY", "1M").open == 24500.0
    assert builder.get_active_candle("NIFTY", "1M").high == 24600.0
    assert builder.get_active_candle("NIFTY", "1M").low == 24500.0

    await builder.process_tick(t3)
    assert persistence.save_candle.called
    assert publisher.publish_candle_closed.called
    assert publisher.publish_candle_started.called


async def test_market_data_service() -> None:
    feed = MagicMock()
    feed.subscribe_symbols = AsyncMock()

    tick_proc = MagicMock()
    tick_proc.process_tick = AsyncMock()
    opt_proc = MagicMock()
    opt_proc.process_option_chain = AsyncMock()
    sess_service = MagicMock()
    candle_repo = MagicMock()
    opt_repo = MagicMock()
    tick_repo = MagicMock()
    candle_builder = MagicMock()
    # Ensure active candle is missed so we hit candle_repo.get_latest
    candle_builder.get_active_candle = MagicMock(return_value=None)

    service = MarketDataService(
        feed=feed,
        tick_processor=tick_proc,
        option_chain_processor=opt_proc,
        market_session_service=sess_service,
        candle_repository=candle_repo,
        option_chain_repository=opt_repo,
        tick_repository=tick_repo,
        candle_builder=candle_builder,
    )

    await service.subscribe_to_symbols(["NIFTY"])
    assert feed.subscribe_symbols.called

    candle_repo.get_latest = AsyncMock(return_value=MagicMock())
    await service.get_latest_candle("NIFTY", "1M")
    assert candle_repo.get_latest.called

    candle_repo.get_recent = AsyncMock(return_value=[])
    await service.get_candles("NIFTY", "1M", 20)
    assert candle_repo.get_recent.called

    opt_repo.get_latest = AsyncMock(return_value=MagicMock())
    await service.get_option_chain("NIFTY")
    assert opt_repo.get_latest.called

    sess_service.current_status = MarketStatus.OPEN
    assert service.get_market_status() == MarketStatus.OPEN

    tick_repo.get_latest = AsyncMock(return_value=MagicMock(price=10.0))
    price = await service.get_live_price("NIFTY")
    assert price == 10.0

    # Test ValueError for missing symbol
    tick_repo.get_latest = AsyncMock(return_value=None)
    with pytest.raises(ValueError):
        await service.get_live_price("INVALID")

    # Test callbacks
    tick = Tick(symbol="NIFTY", price=24500.0, volume=100, timestamp=datetime.now(UTC))
    await service._on_tick(tick)
    assert tick_proc.process_tick.called

    chain = OptionChainData(
        symbol="NIFTY",
        expiry=date(2026, 7, 10),
        strike_prices=[24000.0],
        calls=[],
        puts=[],
        snapshot_timestamp=datetime.now(UTC),
        underlying_price=24050.0,
        pcr=1.0,
        atm_strike=24000.0,
    )
    await service._on_option_chain(chain)
    assert opt_proc.process_option_chain.called


@pytest.mark.asyncio
async def test_market_ws_manager() -> None:
    from fastapi import WebSocket
    from backend.app.modules.market_data.websocket.market_ws import WebSocketManager

    manager = WebSocketManager()
    ws = MagicMock(spec=WebSocket)
    ws.accept = AsyncMock()
    ws.send_json = AsyncMock()

    # Connection is idempotent and deduplicates entries (guarded accept)
    await manager.connect_ticks("NIFTY", ws)
    assert ws.accept.called
    assert ws in manager._tick_connections["NIFTY"]
    await manager.connect_ticks("NIFTY", ws)
    assert manager._tick_connections["NIFTY"].count(ws) == 1

    tick = Tick(symbol="NIFTY", price=24500.0, volume=100, timestamp=datetime.now(UTC))
    await manager.broadcast_tick(tick)
    assert ws.send_json.called

    manager.disconnect_ticks("NIFTY", ws)
    assert "NIFTY" not in manager._tick_connections or ws not in manager._tick_connections["NIFTY"]


# ---------------------------------------------------------------------------
# Test Helpers & Fakes
# ---------------------------------------------------------------------------


class FakeDatabaseManager:

    def __init__(self, session: "FakeSession") -> None:
        self._session = session

    def session(self) -> "FakeSessionContext":
        return FakeSessionContext(self._session)


class FakeSessionContext:

    def __init__(self, session: "FakeSession") -> None:
        self._session = session

    async def __aenter__(self) -> "FakeSession":
        return self._session

    async def __aexit__(self, *_args: object) -> None:
        return None


class FakeSession:

    def __init__(
        self,
        *,
        records: list[object] | None = None,
        get_record: object | None = None,
    ) -> None:
        self.records = records or []
        self.get_record = get_record
        self.added = []
        self.commits = 0
        self.executed = []

    def add(self, record: object) -> None:
        self.added.append(record)

    async def commit(self) -> None:
        self.commits += 1

    async def get(self, _model: object, _identifier: object) -> object | None:
        return self.get_record

    async def execute(self, statement: object) -> "FakeResult":
        self.executed.append(statement)
        return FakeResult(self.records)


class FakeResult:

    def __init__(self, records: list[object]) -> None:
        self._records = records

    def scalars(self) -> list[object]:
        return self._records

    def scalar_one_or_none(self) -> object | None:
        return self._records[0] if self._records else None


def timedelta_ref(days=0):
    from datetime import timedelta

    return timedelta(days=days)


def asyncio_ref():
    import asyncio

    return asyncio
