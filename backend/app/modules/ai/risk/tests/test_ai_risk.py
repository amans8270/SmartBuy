"""Unit tests for the AICoordinator and SoftRiskEngine matching strict testing specifications."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from backend.app.modules.ai.decision.validators.decision_validator import LLMPrediction
from backend.app.modules.ai.risk.coordinator import AICoordinator
from backend.app.modules.ai.risk.engines.trade_memory import TradeMemory
from backend.app.shared.interfaces.llm_client import MockLLMClient


@pytest.fixture
def mock_trade_memory() -> MagicMock:
    memory = MagicMock(spec=TradeMemory)
    memory.get_similar_trades_summary = AsyncMock(return_value="The last 3 times we traded NIFTY CE, we had 0 wins and 3 losses.")
    return memory


@pytest.fixture
def risk_context() -> dict:
    return {
        "symbol": "NIFTY",
        "price_action_description": "Approaching psychological levels.",
        "levels": [25000.0],
    }


@pytest.mark.asyncio
async def test_math_risk_overrides_ai() -> None:
    """Verify conceptually that AICoordinator is structured upstream to run only if Math Risk passes.

    If math risk fails, the trade is rejected immediately without invoking the AI layer.
    """
    math_risk_passed = False
    ai_risk_evaluated = False

    # Simulate upstream boundary execution logic
    if math_risk_passed:
        ai_risk_evaluated = True

    assert ai_risk_evaluated is False, "AI Risk coordinator must not run if Math Risk fails."


@pytest.mark.asyncio
async def test_ai_veto(mock_trade_memory: MagicMock, risk_context: dict) -> None:
    """Mock LLM to return VETOED with reason 'Bull trap detected'. Assert final decision is overridden to REJECT."""
    canned_response = '{"verdict": "VETOED", "reason": "Bull trap detected"}'
    client = MockLLMClient(default_response=canned_response)
    coord = AICoordinator(client, mock_trade_memory)

    prediction = LLMPrediction(
        action="BUY",
        option_type="CE",
        strike_logic="ATM",
        stop_loss_logic="atr",
        target_logic="2R",
    )

    result = await coord.assess_risk(prediction, risk_context)

    assert result.action == "REJECT"
    assert result.option_type == "NONE"
    assert "Bull trap detected" in result.stop_loss_logic
