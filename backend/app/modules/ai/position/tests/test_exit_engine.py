"""Unit tests for the AI ExitEngine."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.ai.position.domain.entities import PositionSnapshot
from backend.app.modules.ai.position.domain.enums import ExitAction
from backend.app.modules.ai.position.services.exit_engine import ExitEngine
from backend.app.shared.interfaces.llm_client import MockLLMClient


@pytest.fixture
def snapshot() -> PositionSnapshot:
    return PositionSnapshot(
        position_id=uuid4(),
        symbol="NIFTY24500CE",
        entry_price=150.0,
        current_price=155.0,
        pnl=250.0,
        pnl_percent=3.33,
        elapsed_minutes=15.0,
        highest_price_since_entry=160.0,
        lowest_price_since_entry=148.0,
        current_stop_loss=130.0,
        target_1=180.0,
        market_action_summary="Consolidating in neutral range",
    )


@pytest.mark.asyncio
async def test_evaluate_tighten_sl(snapshot: PositionSnapshot) -> None:
    canned = (
        "ACTION: TIGHTEN_SL\n"
        "REASONING: Price is stalling below resistance. Lock in some profits or reduce risk.\n"
        "CONFIDENCE: 0.85"
    )
    client = MockLLMClient(default_response=canned)
    engine = ExitEngine(client)

    eval_res = await engine.evaluate(snapshot)
    assert eval_res.action == ExitAction.TIGHTEN_SL
    assert "stalling" in eval_res.reasoning
    assert eval_res.confidence == 0.85
    assert len(client.call_history) == 1
    assert "NIFTY24500CE" in client.call_history[0]["user_prompt"]


@pytest.mark.asyncio
async def test_evaluate_exit_now(snapshot: PositionSnapshot) -> None:
    canned = (
        "ACTION: EXIT_NOW\n"
        "REASONING: Urgent trend reversal confirmed on high volume.\n"
        "CONFIDENCE: 0.95"
    )
    client = MockLLMClient(default_response=canned)
    engine = ExitEngine(client)

    eval_res = await engine.evaluate(snapshot)
    assert eval_res.action == ExitAction.EXIT_NOW
    assert eval_res.confidence == 0.95


@pytest.mark.asyncio
async def test_evaluate_hold(snapshot: PositionSnapshot) -> None:
    canned = (
        "ACTION: HOLD\n"
        "REASONING: Trend remains intact. Let it play out.\n"
        "CONFIDENCE: 0.70"
    )
    client = MockLLMClient(default_response=canned)
    engine = ExitEngine(client)

    eval_res = await engine.evaluate(snapshot)
    assert eval_res.action == ExitAction.HOLD
    assert eval_res.confidence == 0.70


@pytest.mark.asyncio
async def test_evaluate_failed_parse(snapshot: PositionSnapshot) -> None:
    # Garbled response
    canned = "I think you should probably wait. This trade looks decent but might pull back."
    client = MockLLMClient(default_response=canned)
    engine = ExitEngine(client)

    eval_res = await engine.evaluate(snapshot)
    assert eval_res.action == ExitAction.HOLD
    assert "Failed to parse" in eval_res.reasoning
    assert eval_res.confidence == 0.5


@pytest.mark.asyncio
async def test_evaluate_llm_failure(snapshot: PositionSnapshot) -> None:
    client = MagicMock()
    # Mocking exception
    client.complete = AsyncMock(side_effect=RuntimeError("API quota exceeded"))
    engine = ExitEngine(client)

    eval_res = await engine.evaluate(snapshot)
    assert eval_res.action == ExitAction.HOLD
    assert "LLM call failed" in eval_res.reasoning
    assert eval_res.confidence == 0.0
