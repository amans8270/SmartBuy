"""Unit tests for the Market Regime Engine."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient
import pytest

from backend.app.core.config.settings import Settings
from backend.app.core.database.models import MarketRegimeRecord
from backend.app.core.dependency_injection.container import Container
from backend.app.modules.market_data.domain.entities import Candle
from backend.app.modules.market_regime.domain.enums import MarketRegime
from backend.app.modules.market_regime.repositories.regime_repository import RegimeRepository
from backend.app.modules.market_regime.services.regime_detector import RegimeDetector


class FakeRedis:

    def __init__(self) -> None:
        self.data = {}

    async def get(self, key: str) -> str | None:
        return self.data.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.data[key] = value


@pytest.fixture
def base_time() -> datetime:
    return datetime(2026, 7, 10, 9, 30, tzinfo=UTC)


def make_candles(
    prices: list[float], base_time: datetime, high_low_offset: float = 0.5
) -> list[Candle]:
    candles = []
    for i, price in enumerate(prices):
        candles.append(
            Candle(
                symbol="NIFTY",
                timeframe="1M",
                open=price,
                high=price + high_low_offset,
                low=price - high_low_offset,
                close=price,
                volume=100 + i,
                timestamp=base_time + timedelta(minutes=i),
            )
        )
    return candles


@pytest.fixture
def detector() -> tuple[RegimeDetector, MagicMock, MagicMock]:
    candle_repository = MagicMock()
    regime_repository = MagicMock()
    regime_repository.save = AsyncMock()

    redis_client = FakeRedis()
    redis_manager = MagicMock()
    redis_manager.client = redis_client

    event_publisher = MagicMock()
    event_publisher.publish = AsyncMock()

    det = RegimeDetector(
        candle_repository=candle_repository,
        regime_repository=regime_repository,
        redis_manager=redis_manager,
        event_publisher=event_publisher,
    )
    return det, regime_repository, event_publisher


async def test_detect_trending_up(
    detector: tuple[RegimeDetector, MagicMock, MagicMock], base_time: datetime
) -> None:
    det, repo, pub = detector
    # Upward trending prices: 100 -> 135
    prices = [100.0 + i * 0.5 for i in range(70)]
    candles = make_candles(prices, base_time)
    det._candle_repository.get_recent = AsyncMock(return_value=candles)

    regime = await det.analyze_regime("NIFTY", "1M")

    assert regime == MarketRegime.TRENDING_UP
    assert repo.save.called
    assert pub.publish.called


async def test_detect_trending_down(
    detector: tuple[RegimeDetector, MagicMock, MagicMock], base_time: datetime
) -> None:
    det, repo, pub = detector
    # Downward trending prices: 100 -> 65
    prices = [100.0 - i * 0.5 for i in range(70)]
    candles = make_candles(prices, base_time)
    det._candle_repository.get_recent = AsyncMock(return_value=candles)

    regime = await det.analyze_regime("NIFTY", "1M")

    assert regime == MarketRegime.TRENDING_DOWN
    assert repo.save.called
    assert pub.publish.called


async def test_detect_range(
    detector: tuple[RegimeDetector, MagicMock, MagicMock], base_time: datetime
) -> None:
    det, repo, pub = detector
    # Flat range prices oscillating around 100
    prices = [100.0 + (1.0 if i % 2 == 0 else -1.0) for i in range(70)]
    candles = make_candles(prices, base_time, high_low_offset=0.1)
    det._candle_repository.get_recent = AsyncMock(return_value=candles)

    regime = await det.analyze_regime("NIFTY", "1M")

    assert regime == MarketRegime.RANGE


async def test_detect_high_volatility(
    detector: tuple[RegimeDetector, MagicMock, MagicMock], base_time: datetime
) -> None:
    det, repo, pub = detector
    # Moderate prices, but last few candles have huge high-low spans
    prices = [100.0] * 70
    candles = []
    for i, p in enumerate(prices):
        offset = 5.0 if i >= 65 else 0.2  # Spike volatility
        candles.append(
            Candle(
                symbol="NIFTY",
                timeframe="1M",
                open=p,
                high=p + offset,
                low=p - offset,
                close=p,
                volume=100,
                timestamp=base_time + timedelta(minutes=i),
            )
        )

    det._candle_repository.get_recent = AsyncMock(return_value=candles)

    regime = await det.analyze_regime("NIFTY", "1M")

    assert regime == MarketRegime.HIGH_VOLATILITY


async def test_regime_repository() -> None:
    # Basic repo test using a fake DB session
    record = MarketRegimeRecord(
        regime_id=uuid4_ref(),
        symbol="NIFTY",
        timeframe="1M",
        regime="RANGE",
        timestamp=datetime.now(UTC),
    )
    session = FakeSession(records=[record], get_record=record)
    repo = RegimeRepository(FakeDatabaseManager(session))  # type: ignore[arg-type]

    await repo.save("NIFTY", "1M", MarketRegime.RANGE, datetime.now(UTC))
    assert len(session.added) == 1
    assert session.commits == 1

    latest = await repo.get_latest("NIFTY", "1M")
    assert latest.regime == "RANGE"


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


def uuid4_ref():
    from uuid import uuid4

    return uuid4()
