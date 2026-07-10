"""Unit tests for the LearningCoordinator."""

import pytest
import asyncio
from datetime import datetime, UTC
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.core.config.settings import Settings
from backend.app.modules.learning.domain.entities import PostMortem, TradeAnalysis
from backend.app.modules.learning.services.learning_coordinator import LearningCoordinator
from backend.app.shared.events.position import PositionClosed


@pytest.fixture
def mock_settings() -> Settings:
    settings = MagicMock(spec=Settings)
    settings.learning_dataset_export_path = "data/learning_datasets"
    settings.learning_metrics_rolling_days = 30
    return settings


@pytest.mark.asyncio
async def test_coordinator_orchestration(mock_settings: Settings) -> None:
    # 1. Setup mock repositories
    pos_repo = MagicMock()
    pos = MagicMock()
    pos.position_id = uuid4()
    pos.correlation_id = uuid4()
    pos.symbol = "NIFTY24500CE"
    pos.option_type = "CE"
    pos.entry_price = 150.0
    pos.exit_price = 120.0
    pos.pnl = -1500.0
    pos.exit_reason = "STOP_LOSS"
    pos.highest_price_since_entry = 150.0
    pos.lowest_price_since_entry = 120.0
    pos.target_1 = 180.0
    pos_repo.get = AsyncMock(return_value=pos)

    rec_repo = MagicMock()
    rec_repo.get = AsyncMock(return_value=None)

    res_repo = MagicMock()
    res_repo.get = AsyncMock(return_value=None)

    learn_repo = MagicMock()
    learn_repo.save = AsyncMock()
    learn_repo.get_recent = AsyncMock(return_value=[])

    agent_score_repo = MagicMock()
    agent_score_repo.save = AsyncMock()
    agent_score_repo.get_latest = AsyncMock(return_value=None)

    dataset_repo = MagicMock()
    dataset_repo.save = AsyncMock()
    dataset_repo.get_count = AsyncMock(return_value=12)

    post_mortem_repo = MagicMock()
    post_mortem_repo.save = AsyncMock()

    # LLM Client Mock
    llm = MagicMock()
    llm.complete = AsyncMock(return_value="ANALYSIS: thesis failed\nFAILURE_REASONS: BAD_ENTRY")

    # Publisher Mock
    pub = MagicMock()
    pub.publish = AsyncMock()

    # 2. Instantiate coordinator
    coord = LearningCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=mock_settings,
        research_repository=res_repo,
        recommendation_repository=rec_repo,
        position_repository=pos_repo,
        learning_repository=learn_repo,
        agent_score_repository=agent_score_repo,
        dataset_repository=dataset_repo,
        post_mortem_repository=post_mortem_repo,
        llm_client=llm,
        event_publisher=pub,
    )

    # 3. Simulate event
    event = PositionClosed(
        correlation_id=pos.correlation_id,
        position_id=pos.position_id,
        symbol=pos.symbol,
        direction="BUY",
        exit_price=120.0,
        entry_price=150.0,
        quantity=50,
        pnl=-1500.0,
        pnl_pct=-20.0,
    )
    import asyncio
    await coord.on_position_closed(event)
    await asyncio.sleep(0.05)  # Yield execution to allow spawned background task to run

    # 4. Verify all components were called
    pos_repo.get.assert_called_once_with(pos.position_id)
    learn_repo.save.assert_called_once()
    post_mortem_repo.save.assert_called_once()
    dataset_repo.save.assert_called_once()
    learn_repo.get_recent.assert_called_once()

    # 5. Verify events published
    pub.publish.assert_called()
    published_events = [args[0][0] for args in pub.publish.call_args_list]
    event_names = [e.event_name for e in published_events]
    assert "PostTradeAnalysisCompleted" in event_names
    assert "DatasetUpdated" in event_names


@pytest.mark.asyncio
async def test_coordinator_graceful_missing_position(mock_settings: Settings) -> None:
    pos_repo = MagicMock()
    pos_repo.get = AsyncMock(return_value=None)  # Not found

    pub = MagicMock()
    pub.publish = AsyncMock()

    coord = LearningCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=mock_settings,
        research_repository=MagicMock(),
        recommendation_repository=MagicMock(),
        position_repository=pos_repo,
        learning_repository=MagicMock(),
        agent_score_repository=MagicMock(),
        dataset_repository=MagicMock(),
        post_mortem_repository=MagicMock(),
        llm_client=MagicMock(),
        event_publisher=pub,
    )

    event = PositionClosed(
        correlation_id=uuid4(),
        position_id=uuid4(),
        symbol="NIFTY",
        direction="BUY",
        exit_price=100.0,
        entry_price=100.0,
        quantity=50,
        pnl=0.0,
        pnl_pct=0.0,
    )
    await coord.on_position_closed(event)
    await asyncio.sleep(0.05)

    # Verify no publish calls were made since position wasn't found
    pub.publish.assert_not_called()
