"""Unit tests for the DecisionCoordinator."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.core.config.settings import Settings
from backend.app.modules.decision.services.decision_coordinator import DecisionCoordinator
from backend.app.modules.decision.services.prompt_registry import PromptRegistry
from backend.app.shared.events.research import ResearchCompleted


@pytest.fixture
def mock_settings() -> Settings:
    settings = MagicMock(spec=Settings)
    return settings


def _make_mock_report() -> MagicMock:
    report = MagicMock()
    report.overall_bias = "BULLISH"
    report.confidence_score = 75.0
    report.conflicting_evidence = []
    report.supporting_evidence = ["Strong EMA alignment"]
    
    report.trend_analysis = MagicMock()
    report.trend_analysis.direction = "BULLISH"
    report.trend_analysis.ema_alignment = "bullish"
    
    report.momentum_analysis = MagicMock()
    report.momentum_analysis.overbought_oversold = "NORMAL"
    
    report.options_analysis = MagicMock()
    report.options_analysis.pcr_value = 1.2
    
    return report


@pytest.mark.asyncio
async def test_decision_coordinator_approve_path(mock_settings: Settings) -> None:
    res_repo = MagicMock()
    report = _make_mock_report()
    res_repo.get = AsyncMock(return_value=report)

    rec_repo = MagicMock()
    rec_repo.save = AsyncMock()

    chain_repo = MagicMock()
    chain = MagicMock()
    chain.underlying_price = 24000.0
    chain.calls = []
    chain_repo.get_latest = AsyncMock(return_value=chain)

    redis = MagicMock()
    redis.client = MagicMock()
    redis.client.get = AsyncMock(return_value=None)

    pub = MagicMock()
    pub.publish = AsyncMock()

    llm = MagicMock()
    llm.complete = AsyncMock(return_value="APPROVE: Thesis looks strong.")

    registry = PromptRegistry(None)  # Defaults to 35% accuracy addendum

    coord = DecisionCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=mock_settings,
        redis_manager=redis,
        option_chain_repository=chain_repo,
        research_repository=res_repo,
        recommendation_repository=rec_repo,
        event_publisher=pub,
        llm_client=llm,
        prompt_registry=registry,
    )

    event = ResearchCompleted(
        correlation_id=uuid4(),
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    await coord.on_research_completed(event)

    # Verify LLM was called with the addendum in the system prompt
    llm.complete.assert_called_once()
    system_prompt_called = llm.complete.call_args[0][0]
    assert "TrendAI agent currently has a 35% accuracy" in system_prompt_called

    # Verify recommendation was saved as BUY
    rec_repo.save.assert_called_once()
    saved = rec_repo.save.call_args[0][0]
    assert saved.action == "BUY"


@pytest.mark.asyncio
async def test_decision_coordinator_reject_path(mock_settings: Settings) -> None:
    res_repo = MagicMock()
    report = _make_mock_report()
    res_repo.get = AsyncMock(return_value=report)

    rec_repo = MagicMock()
    rec_repo.save = AsyncMock()

    chain_repo = MagicMock()
    chain = MagicMock()
    chain.underlying_price = 24000.0
    chain.calls = []
    chain_repo.get_latest = AsyncMock(return_value=chain)

    redis = MagicMock()
    redis.client = MagicMock()
    redis.client.get = AsyncMock(return_value=None)

    pub = MagicMock()
    pub.publish = AsyncMock()

    # LLM rejects the trade due to TrendAI poor accuracy
    llm = MagicMock()
    llm.complete = AsyncMock(return_value="REJECT: TrendAI is unreliable.")

    registry = PromptRegistry(None)

    coord = DecisionCoordinator(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=mock_settings,
        redis_manager=redis,
        option_chain_repository=chain_repo,
        research_repository=res_repo,
        recommendation_repository=rec_repo,
        event_publisher=pub,
        llm_client=llm,
        prompt_registry=registry,
    )

    event = ResearchCompleted(
        correlation_id=uuid4(),
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    await coord.on_research_completed(event)

    # Verify recommendation action changed to WAIT
    rec_repo.save.assert_called_once()
    saved = rec_repo.save.call_args[0][0]
    assert saved.action == "WAIT"
    assert "rejected by LLM review" in saved.reasoning
