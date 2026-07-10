"""Unit tests for the MetricsEngine."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.learning.domain.entities import AgentScore, TradeAnalysis
from backend.app.modules.learning.services.metrics_engine import MetricsEngine


@pytest.fixture
def mock_score_repo() -> MagicMock:
    repo = MagicMock()
    repo.save = AsyncMock()
    repo.get_latest = AsyncMock(return_value=None)
    return repo


@pytest.fixture
def mock_publisher() -> MagicMock:
    pub = MagicMock()
    pub.publish = AsyncMock()
    return pub


@pytest.fixture
def analyses() -> list[TradeAnalysis]:
    return [
        TradeAnalysis(
            position_id=uuid4(),
            correlation_id=uuid4(),
            outcome="WIN",
            research_quality_score=70.0,
            decision_quality_score=100.0,
            execution_quality_score=95.0,
            agent_scores=[
                AgentScore(agent_name="Research Department", score=70.0, contribution_summary="Matched CE"),
                AgentScore(agent_name="Decision Department", score=100.0, contribution_summary="Target hit"),
            ],
            lessons_learned=[],
        ),
        TradeAnalysis(
            position_id=uuid4(),
            correlation_id=uuid4(),
            outcome="LOSS",
            research_quality_score=30.0,
            decision_quality_score=0.0,
            execution_quality_score=98.0,
            agent_scores=[
                AgentScore(agent_name="Research Department", score=30.0, contribution_summary="Failed bias"),
                AgentScore(agent_name="Decision Department", score=0.0, contribution_summary="SL hit"),
            ],
            lessons_learned=[],
        ),
    ]


@pytest.mark.asyncio
async def test_calculate_rolling_metrics(mock_score_repo: MagicMock, mock_publisher: MagicMock, analyses: list[TradeAnalysis]) -> None:
    engine = MetricsEngine(mock_score_repo, mock_publisher)

    record = await engine.calculate_rolling_metrics("Research Department", analyses, days=30)

    assert record.agent_name == "Research Department"
    assert record.score == 50.0  # Average of 70.0 and 30.0
    assert record.trade_count == 2
    assert record.win_count == 1
    assert record.loss_count == 1


@pytest.mark.asyncio
async def test_update_all_agent_scores(mock_score_repo: MagicMock, mock_publisher: MagicMock, analyses: list[TradeAnalysis]) -> None:
    # Setup old scores
    old_research = MagicMock()
    old_research.score = 65.0
    mock_score_repo.get_latest.side_effect = lambda name: old_research if "research" in name.lower() else None

    engine = MetricsEngine(mock_score_repo, mock_publisher)

    records = await engine.update_all_agent_scores(analyses)

    assert len(records) == 2
    assert mock_score_repo.save.call_count == 2

    # Verify event published for Research Department (changed from 65.0 to 50.0)
    mock_publisher.publish.assert_called()
    published_events = [args[0][0] for args in mock_publisher.publish.call_args_list]
    event_names = [e.event_name for e in published_events]
    assert "AgentScoreUpdated" in event_names
    score_update_event = [e for e in published_events if e.event_name == "AgentScoreUpdated"][0]
    assert score_update_event.agent_name == "Research Department"
    assert score_update_event.old_score == 65.0
    assert score_update_event.new_score == 50.0
