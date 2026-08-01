"""Unit tests for the DecisionCoordinator.

These drive the real event pipeline: OpportunityCreated + ResearchCompleted
cache evidence per correlation_id, and DebateCompleted triggers
execute_evaluation, which persists a TradeRecommendation and publishes
DecisionCompleted. (The LLM client is a reserved legacy dependency and is
not part of the deterministic evaluation path.)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.core.config.settings import Settings
from backend.app.modules.decision.services.decision_coordinator import DecisionCoordinator
from backend.app.modules.decision.services.prompt_registry import PromptRegistry
from backend.app.shared.events.debate import DebateCompleted
from backend.app.shared.events.opportunity import OpportunityCreated
from backend.app.shared.events.research import ResearchCompleted


@pytest.fixture
def mock_settings() -> Settings:
    settings = MagicMock(spec=Settings)
    return settings


class _FakeReport:
    """Research repository report double with a real model_dump()."""

    def __init__(self, confidence: float) -> None:
        self._confidence = confidence

    def model_dump(self) -> dict:
        return {
            "overall_research_confidence": self._confidence,
            "supporting_evidence": ["Strong EMA alignment"],
        }


def _make_coordinator():
    rec_repo = MagicMock()
    rec_repo.save = AsyncMock()

    res_repo = MagicMock()
    res_repo.get = AsyncMock(return_value=_FakeReport(confidence=85.0))

    # The coordinator awaits these — plain MagicMock defaults are not awaitable.
    decision_repo = MagicMock()
    decision_repo.save_session = AsyncMock()
    decision_repo.update_session_status = AsyncMock()
    decision_repo.save_decision_report = AsyncMock()
    decision_repo.log_recommendation_history = AsyncMock()
    decision_repo.log_decision_event = AsyncMock()
    decision_repo.update_decision_statistics = AsyncMock()

    redis = MagicMock()
    redis.client = MagicMock()
    redis.client.get = AsyncMock(return_value=None)
    redis.client.set = AsyncMock()
    redis.client.setex = AsyncMock()
    redis.client.hset = AsyncMock()
    redis.client.hget = AsyncMock()

    pub = MagicMock()
    pub.publish = AsyncMock()

    coord = DecisionCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(spec=Settings),
        decision_repository=decision_repo,
        redis_manager=redis,
        option_chain_repository=MagicMock(),
        research_repository=res_repo,
        recommendation_repository=rec_repo,
        event_publisher=pub,
        llm_client=MagicMock(),
        prompt_registry=PromptRegistry(None),
    )
    return coord, rec_repo, pub


async def _drive_pipeline(coord: DecisionCoordinator, correlation_id, outcome: str, strength: float) -> None:
    opp = OpportunityCreated(
        correlation_id=correlation_id,
        opportunity_id=str(correlation_id),
        instrument="NIFTY",
        option="24500 CE",
        strategy="VWAP Bounce",
        score=85.0,
        priority=1,
        market_regime="TRENDING_BULLISH",
        reason="Trend continuation detected",
        created_at="2026-08-03T05:30:00+00:00",
    )
    await coord.on_opportunity_created(opp)

    research = ResearchCompleted(
        correlation_id=correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=85.0,
    )
    await coord.on_research_completed(research)

    debate = DebateCompleted(
        correlation_id=correlation_id,
        session_id=str(uuid4()),
        opportunity_id=str(correlation_id),
        outcome=outcome,
        strength=strength,
        timestamp="2026-08-03T05:31:00+00:00",
    )
    await coord.on_debate_completed(debate)


@pytest.mark.asyncio
async def test_decision_coordinator_approve_path(mock_settings: Settings) -> None:
    """Strong research + passed debate → BUY recommendation is persisted and published."""
    coord, rec_repo, pub = _make_coordinator()
    await _drive_pipeline(coord, uuid4(), outcome="PASSED", strength=80.0)

    rec_repo.save.assert_called_once()
    saved = rec_repo.save.call_args[0][0]
    assert saved.action == "BUY"
    assert pub.publish.called


@pytest.mark.asyncio
async def test_decision_coordinator_reject_path(mock_settings: Settings) -> None:
    """Failed debate hard-rejects; the persisted record carries a non-actionable action."""
    coord, rec_repo, pub = _make_coordinator()
    await _drive_pipeline(coord, uuid4(), outcome="FAILED", strength=20.0)

    rec_repo.save.assert_called_once()
    saved = rec_repo.save.call_args[0][0]
    assert saved.action in {"WAIT", "REJECT"}
    assert pub.publish.called
