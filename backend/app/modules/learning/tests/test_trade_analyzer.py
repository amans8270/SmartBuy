"""Unit tests for the TradeAnalyzer."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.learning.services.trade_analyzer import TradeAnalyzer
from backend.app.shared.interfaces.llm_client import MockLLMClient


@pytest.fixture
def mock_position() -> MagicMock:
    pos = MagicMock()
    pos.position_id = uuid4()
    pos.correlation_id = uuid4()
    pos.symbol = "NIFTY24500CE"
    pos.option_type = "CE"
    pos.direction = "BUY"
    pos.entry_price = 150.0
    pos.exit_price = 120.0
    pos.pnl = -1500.0  # Loss
    return pos


@pytest.fixture
def mock_recommendation() -> MagicMock:
    rec = MagicMock()
    rec.entry_price = 150.0
    return rec


@pytest.fixture
def mock_research() -> MagicMock:
    res = MagicMock()
    res.overall_bias = "BULLISH"
    res.trend_analysis = MagicMock()
    res.trend_analysis.model_dump = MagicMock(return_value={"direction": "BULLISH"})
    return res


@pytest.mark.asyncio
async def test_analyze_loss_post_mortem(mock_position: MagicMock, mock_recommendation: MagicMock, mock_research: MagicMock) -> None:
    canned = (
        "ANALYSIS: The bullish thesis failed because the market entered a sharp consolidation pattern "
        "and failed to sustain the breakout above the daily high. Technical indicators were overbought.\n"
        "FAILURE_REASONS: OVERBOUGHT_RSI, FAILED_BREAKOUT, NO_MOMENTUM"
    )
    client = MockLLMClient(default_response=canned)
    analyzer = TradeAnalyzer(client)

    post_mortem = await analyzer.analyze(mock_position, mock_recommendation, mock_research)

    assert post_mortem.outcome == "LOSS"
    assert "thesis failed" in post_mortem.analysis_text
    assert "OVERBOUGHT_RSI" in post_mortem.failure_reasons
    assert "FAILED_BREAKOUT" in post_mortem.failure_reasons
    assert post_mortem.research_bias == "BULLISH"
    assert post_mortem.pnl == -1500.0


@pytest.mark.asyncio
async def test_analyze_win_post_mortem(mock_position: MagicMock, mock_recommendation: MagicMock, mock_research: MagicMock) -> None:
    mock_position.pnl = 2000.0  # Win
    mock_position.exit_price = 190.0

    canned = (
        "ANALYSIS: The trade was successful as the bullish breakout was well supported by strong daily volume "
        "and EMA crossovers confirmed the trend.\n"
        "FAILURE_REASONS: STRONG_VOLUME, TREND_CONFIRMATION"
    )
    client = MockLLMClient(default_response=canned)
    analyzer = TradeAnalyzer(client)

    post_mortem = await analyzer.analyze(mock_position, mock_recommendation, mock_research)

    assert post_mortem.outcome == "WIN"
    assert "successful" in post_mortem.analysis_text
    assert "STRONG_VOLUME" in post_mortem.failure_reasons
    assert post_mortem.pnl == 2000.0


@pytest.mark.asyncio
async def test_analyze_llm_failure(mock_position: MagicMock, mock_recommendation: MagicMock, mock_research: MagicMock) -> None:
    client = MagicMock()
    client.complete = AsyncMock(side_effect=RuntimeError("Connection timeout"))
    analyzer = TradeAnalyzer(client)

    post_mortem = await analyzer.analyze(mock_position, mock_recommendation, mock_research)

    assert post_mortem.outcome == "LOSS"
    assert "LLM Post-Mortem failed" in post_mortem.analysis_text
    assert "LLM_API_ERROR" in post_mortem.failure_reasons
