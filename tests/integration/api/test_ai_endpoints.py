"""AI organization endpoints integration tests."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.modules.ai_governor.domain.context import WorkflowContext
from backend.app.modules.ai_governor.domain.enums import AIOperationalState
from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.research.domain.entities import (
    MomentumResult,
    OptionsResult,
    PriceActionResult,
    ResearchReport,
    TrendResult,
)


def test_research_report_endpoint(app: FastAPI) -> None:
    """Validate GET /api/v1/research/{correlation_id} return code and structure."""
    correlation_id = uuid4()
    mock_report = ResearchReport(
        correlation_id=correlation_id,
        overall_bias="BULLISH",
        confidence_score=75.0,
        trend_analysis=TrendResult(direction="BULLISH", strength=50.0, ema_alignment="bullish"),
        momentum_analysis=MomentumResult(rsi_value=55.0, macd_signal=0.1, overbought_oversold="NORMAL"),
        options_analysis=OptionsResult(pcr_value=1.1, max_pain=24000.0, oi_concentration="puts"),
        price_action_analysis=PriceActionResult(structure="BULLISH", nearest_support=23900.0, nearest_resistance=24100.0),
        supporting_evidence=[],
        conflicting_evidence=[],
    )

    with TestClient(app) as client:
        client.app.state.container.research_repository.get = AsyncMock(return_value=mock_report)
        response = client.get(f"/api/v1/research/{correlation_id}")

    assert response.status_code == 200
    assert response.json()["overall_bias"] == "BULLISH"


def test_trade_recommendation_endpoint(app: FastAPI) -> None:
    """Validate GET /api/v1/decision/{correlation_id} return code and structure."""
    correlation_id = uuid4()
    mock_rec = TradeRecommendation(
        correlation_id=correlation_id,
        action="BUY",
        symbol="NIFTY",
        option_type="CE",
        strike_price=24000.0,
        entry_price=150.0,
        stop_loss=120.0,
        target_1=195.0,
        quantity=1,
        probability_score=75.0,
        confidence_score=70.0,
        risk_reward_ratio=1.5,
        reasoning="Bullish",
        key_factors=[],
    )

    with TestClient(app) as client:
        client.app.state.container.recommendation_repository.get = AsyncMock(return_value=mock_rec)
        response = client.get(f"/api/v1/decision/{correlation_id}")

    assert response.status_code == 200
    assert response.json()["action"] == "BUY"


def test_workflow_context_endpoint(app: FastAPI) -> None:
    """Validate GET /api/v1/ai/workflow return code and structure."""
    correlation_id = uuid4()
    mock_workflow = WorkflowContext(
        correlation_id=correlation_id,
        ai_state=AIOperationalState.ANALYZING,
    )

    with TestClient(app) as client:
        client.app.state.container.governor_service.get_active_workflow = MagicMock(return_value=mock_workflow)
        response = client.get("/api/v1/ai/workflow")

    assert response.status_code == 200
    assert response.json()["ai_state"] == "ANALYZING"
