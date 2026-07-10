"""Unit tests for the DecisionCoordinator and its engines matching strict testing specifications."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from backend.app.modules.ai.decision.coordinator import DecisionCoordinator
from backend.app.modules.ai.decision.validators.decision_validator import LLMPrediction
from backend.app.shared.interfaces.llm_client import MockLLMClient


@pytest.fixture
def research_context() -> dict:
    return {
        "symbol": "NIFTY",
        "overall_bias": "BULLISH",
        "confidence_score": 85.0,
        "trend_analysis": {"direction": "BULLISH"},
        "agent_reports": [
            {"agent": "TrendAI", "bias": "BULLISH"},
            {"agent": "OptionsChainAI", "bias": "BULLISH"},
        ],
    }


@pytest.fixture
def mentor_context() -> dict:
    return {
        "bias": "BULLISH",
        "focus": "Breakouts",
        "avoid": "None",
    }


@pytest.mark.asyncio
async def test_successful_buy_decision(research_context: dict, mentor_context: dict) -> None:
    """Mock LLM returns valid BUY JSON. Assert DecisionReport.prediction.action == 'BUY'."""
    client = MockLLMClient()
    client.enqueue_response("85")  # Probability
    client.enqueue_response("NONE")  # Conflicts
    client.enqueue_response(
        '{"action": "BUY", "option_type": "CE", "strike_logic": "ATM", "stop_loss_logic": "atr", "target_logic": "rr"}'
    )  # Recommendation
    client.enqueue_response("Bullish EMA breakout. Option strike selected ATM CE.")  # Explanation

    coord = DecisionCoordinator(client)
    report = await coord.decide(research_context, mentor_context)

    assert report.prediction.action == "BUY"
    assert report.prediction.option_type == "CE"
    assert report.prediction.strike_logic == "ATM"


@pytest.mark.asyncio
async def test_llm_hallucination_fallback(research_context: dict, mentor_context: dict) -> None:
    """Mock LLM returns text instead of JSON. Assert DecisionReport.prediction.action == 'WAIT'."""
    client = MockLLMClient()
    client.enqueue_response("50")  # Probability
    client.enqueue_response("NONE")  # Conflicts
    client.enqueue_response("I think you should buy right now!")  # Hallucinated recommendation
    client.enqueue_response("Fallback applied.")  # Explanation

    coord = DecisionCoordinator(client)
    report = await coord.decide(research_context, mentor_context)

    # Validation fails on "I think you should buy..." so fallback returns action="WAIT"
    assert report.prediction.action == "WAIT"
    assert report.prediction.option_type == "NONE"


@pytest.mark.asyncio
async def test_conflict_detection(research_context: dict, mentor_context: dict) -> None:
    """Mock LLM to return a conflict string. Assert it appears in the final report."""
    client = MockLLMClient()
    client.enqueue_response("60")  # Probability
    client.enqueue_response("TrendAI is BULLISH but OptionsChainAI is BEARISH indicating heavy put writing.")  # Conflicts
    client.enqueue_response(
        '{"action": "WAIT", "option_type": "NONE", "strike_logic": "NONE", "stop_loss_logic": "none", "target_logic": "none"}'
    )  # Recommendation
    client.enqueue_response("Waiting due to signal conflicts.")  # Explanation

    coord = DecisionCoordinator(client)
    report = await coord.decide(research_context, mentor_context)

    assert len(report.conflicts) > 0
    assert "TrendAI is BULLISH" in report.conflicts[0]
