"""Unit tests for IndicatorEngineService and REST API."""

from datetime import UTC, datetime, timedelta
import json
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient
import pytest

from backend.app.core.config.settings import Settings
from backend.app.core.dependency_injection.container import Container
from backend.app.main import create_application
from backend.app.modules.indicator_engine.domain.entities import (
    IndicatorSet,
    IndicatorValue,
)
from backend.app.modules.indicator_engine.services.indicator_engine_service import (
    IndicatorEngineService,
)
from backend.app.modules.market_data.domain.entities import Candle
from backend.app.shared.events.market import CandleClosed


class FakeRedis:

    def __init__(self) -> None:
        self.data = {}

    async def get(self, key: str) -> str | None:
        return self.data.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.data[key] = value


@pytest.fixture
def fake_candles() -> list[Candle]:
    start_time = datetime(2026, 7, 10, 9, 30, tzinfo=UTC)
    return [
        Candle(
            symbol="NIFTY",
            timeframe="1M",
            open=100.0,
            high=102.0,
            low=98.0,
            close=101.0,
            volume=500,
            timestamp=start_time + timedelta(minutes=i),
        )
        for i in range(100)
    ]


@pytest.fixture
def indicator_service(fake_candles: list[Candle]) -> IndicatorEngineService:
    rabbitmq_manager = MagicMock()
    dead_letter_repo = MagicMock()
    settings = Settings()

    # Mock Redis client
    redis_client = FakeRedis()
    redis_manager = MagicMock()
    redis_manager.client = redis_client

    # Mock Candle Repository
    candle_repository = MagicMock()
    candle_repository.get_recent = AsyncMock(return_value=fake_candles)

    # Mock Event Publisher
    event_publisher = MagicMock()
    event_publisher.publish = AsyncMock()

    service = IndicatorEngineService(
        rabbitmq_manager=rabbitmq_manager,
        dead_letter_repository=dead_letter_repo,
        settings=settings,
        redis_manager=redis_manager,
        candle_repository=candle_repository,
        event_publisher=event_publisher,
    )
    return service


async def test_calculate_all_caches_to_redis(
    indicator_service: IndicatorEngineService,
) -> None:
    res = await indicator_service.calculate_all("NIFTY", "1M")

    assert isinstance(res, IndicatorSet)
    assert "EMA_9" in res.indicators
    assert "RSI" in res.indicators

    # Verify cached in Redis
    cached = await indicator_service._redis_manager.client.get(
        "indicator:NIFTY:1M:RSI"
    )
    assert cached is not None
    val = IndicatorValue.model_validate(json.loads(cached))
    assert val.name == "RSI"


async def test_calculate_indicator_from_cache(
    indicator_service: IndicatorEngineService,
) -> None:
    # Pre-cache a value
    redis_client = indicator_service._redis_manager.client
    cached_val = IndicatorValue(
        name="RSI",
        value=65.5,
        timestamp=datetime.now(UTC),
        symbol="NIFTY",
        timeframe="1M",
    )
    await redis_client.set(
        "indicator:NIFTY:1M:RSI", cached_val.model_dump_json()
    )

    res = await indicator_service.calculate_indicator("NIFTY", "1M", "RSI")
    assert res.value == 65.5


async def test_calculate_indicator_recalculates_on_miss(
    indicator_service: IndicatorEngineService,
) -> None:
    # Verify it calculates when not cached
    res = await indicator_service.calculate_indicator("NIFTY", "1M", "EMA_9")
    assert res.name == "EMA_9"
    assert res.value > 0.0


async def test_on_candle_closed(
    indicator_service: IndicatorEngineService,
) -> None:
    event = CandleClosed(
        correlation_id=uuid4_ref(),
        symbol="NIFTY",
        timeframe="1M",
        open=100.0,
        high=102.0,
        low=98.0,
        close=101.0,
        volume=500,
        candle_timestamp=datetime.now(UTC).isoformat(),
    )
    await indicator_service.on_candle_closed(event)

    # Verify events are published
    assert indicator_service._event_publisher.publish.call_count >= 6





def uuid4_ref():
    from uuid import uuid4

    return uuid4()
