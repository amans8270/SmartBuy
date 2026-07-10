"""Unit tests for the AI PositionCoordinator."""

import pytest
from datetime import datetime, UTC
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.core.config.settings import Settings
from backend.app.modules.ai.position.domain.entities import ExitEvaluation
from backend.app.modules.ai.position.domain.enums import ExitAction
from backend.app.modules.ai.position.services.position_coordinator import PositionCoordinator
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import PositionStatus
from backend.app.shared.events.market import TickReceived


@pytest.fixture
def mock_settings() -> Settings:
    settings = MagicMock(spec=Settings)
    settings.ai_position_tick_throttle_seconds = 10
    settings.ai_position_eval_interval_seconds = 30
    return settings


@pytest.fixture
def active_position() -> ActivePosition:
    return ActivePosition(
        position_id=uuid4(),
        correlation_id=uuid4(),
        symbol="NIFTY24500CE",
        option_type="CE",
        strike_price=24500.0,
        entry_price=150.0,
        current_price=150.0,
        quantity=50,
        entry_time=datetime.now(UTC),
        initial_stop_loss=130.0,
        current_stop_loss=130.0,
        target_1=180.0,
        status=PositionStatus.OPENED,
    )


@pytest.mark.asyncio
async def test_coordinator_tick_throttling(mock_settings: Settings, active_position: ActivePosition) -> None:
    # Setup mocks
    pos_mgr = MagicMock()
    pos_mgr.get_active_position = MagicMock(return_value=active_position)

    exit_eng = MagicMock()
    exit_eng.evaluate = AsyncMock(
        return_value=ExitEvaluation(action=ExitAction.HOLD, reasoning="Fine", confidence=0.9)
    )

    exit_repo = MagicMock()
    exit_repo.save = AsyncMock()

    pub = MagicMock()
    pub.publish = AsyncMock()

    # Time tracking mocks
    current_time = 100.0
    def clock_func():
        return current_time

    coord = PositionCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=mock_settings,
        position_manager=pos_mgr,
        exit_engine=exit_eng,
        exit_rec_repository=exit_repo,
        event_publisher=pub,
        clock=clock_func,
    )

    # 1. First tick processed
    tick1 = TickReceived(symbol="NIFTY24500CE", price=151.0, volume=1000, timestamp_ns=0, correlation_id=uuid4())
    await coord.on_tick_received(tick1)
    assert coord._last_tick_processed_at == 100.0
    assert exit_eng.evaluate.call_count == 1

    # 2. Immediate second tick (should be throttled)
    current_time = 105.0  # elapsed 5s, less than 10s throttle
    tick2 = TickReceived(symbol="NIFTY24500CE", price=152.0, volume=1000, timestamp_ns=0, correlation_id=uuid4())
    await coord.on_tick_received(tick2)
    assert coord._last_tick_processed_at == 100.0  # unchanged
    assert exit_eng.evaluate.call_count == 1  # unchanged


@pytest.mark.asyncio
async def test_coordinator_eval_interval(mock_settings: Settings, active_position: ActivePosition) -> None:
    pos_mgr = MagicMock()
    pos_mgr.get_active_position = MagicMock(return_value=active_position)

    exit_eng = MagicMock()
    exit_eng.evaluate = AsyncMock(
        return_value=ExitEvaluation(action=ExitAction.HOLD, reasoning="Fine", confidence=0.9)
    )

    exit_repo = MagicMock()
    exit_repo.save = AsyncMock()

    pub = MagicMock()
    pub.publish = AsyncMock()

    current_time = 100.0
    def clock_func():
        return current_time

    coord = PositionCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=mock_settings,
        position_manager=pos_mgr,
        exit_engine=exit_eng,
        exit_rec_repository=exit_repo,
        event_publisher=pub,
        clock=clock_func,
    )

    # Tick 1 (t=100) -> evaluation triggers
    tick1 = TickReceived(symbol="NIFTY24500CE", price=151.0, volume=1000, timestamp_ns=0, correlation_id=uuid4())
    await coord.on_tick_received(tick1)
    assert exit_eng.evaluate.call_count == 1

    # Tick 2 (t=115) -> elapsed 15s (passes tick throttle of 10s, but does not pass eval interval of 30s)
    current_time = 115.0
    tick2 = TickReceived(symbol="NIFTY24500CE", price=152.0, volume=1000, timestamp_ns=0, correlation_id=uuid4())
    await coord.on_tick_received(tick2)
    assert exit_eng.evaluate.call_count == 1  # no new evaluation

    # Tick 3 (t=135) -> elapsed 35s since t=100. Evaluation should trigger.
    current_time = 135.0
    tick3 = TickReceived(symbol="NIFTY24500CE", price=153.0, volume=1000, timestamp_ns=0, correlation_id=uuid4())
    await coord.on_tick_received(tick3)
    assert exit_eng.evaluate.call_count == 2


@pytest.mark.asyncio
async def test_coordinator_exit_event_published(mock_settings: Settings, active_position: ActivePosition) -> None:
    pos_mgr = MagicMock()
    pos_mgr.get_active_position = MagicMock(return_value=active_position)

    exit_eng = MagicMock()
    exit_eng.evaluate = AsyncMock(
        return_value=ExitEvaluation(action=ExitAction.TIGHTEN_SL, reasoning="Momentum loss", confidence=0.85)
    )

    exit_repo = MagicMock()
    exit_repo.save = AsyncMock()

    pub = MagicMock()
    pub.publish = AsyncMock()

    coord = PositionCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=mock_settings,
        position_manager=pos_mgr,
        exit_engine=exit_eng,
        exit_rec_repository=exit_repo,
        event_publisher=pub,
    )

    tick = TickReceived(symbol="NIFTY24500CE", price=151.0, volume=1000, timestamp_ns=0, correlation_id=uuid4())
    await coord.on_tick_received(tick)

    # Verify ExitRecommended is published
    pub.publish.assert_called_once()
    event = pub.publish.call_args[0][0]
    assert event.event_name == "ExitRecommended"
    assert event.action == "TIGHTEN_SL"
    assert event.reasoning == "Momentum loss"
    assert event.confidence == 0.85

    # Verify saved in repo
    exit_repo.save.assert_called_once()
