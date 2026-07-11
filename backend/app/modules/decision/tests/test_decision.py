"""Decision Department unit and integration tests."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4, UUID
import pytest

from backend.app.modules.decision.domain.entities import DecisionReport
from backend.app.modules.decision.domain.enums import DecisionStatus, DecisionRecommendation, TradeQuality
from backend.app.modules.decision.domain.exceptions import ValidationException
from backend.app.modules.decision.scoring.evidence_scoring import EvidenceScoringEngine
from backend.app.modules.decision.scoring.trade_quality import TradeQualityEngine
from backend.app.modules.decision.probability.probability_engine import HistoricalProbabilityEngine
from backend.app.modules.decision.recommendation.recommendation_engine import RecommendationEngine
from backend.app.modules.decision.explanation.explanation_generator import ExplanationGenerator
from backend.app.modules.decision.validator.decision_validator import DecisionValidator
from backend.app.modules.decision.validator.report_builder import DecisionReportBuilder
from backend.app.modules.decision.services.decision_coordinator import DecisionCoordinator


def test_evidence_scoring_engine() -> None:
    engine = EvidenceScoringEngine()
    
    score = engine.calculate_evidence_score(
        research_confidence=90.0,
        debate_strength=80.0,
        strategy_score=95.0,
        market_quality=85.0,
        liquidity=75.0,
        historical_reliability=0.90,
    )
    assert 80.0 <= score <= 99.0


def test_trade_quality_engine() -> None:
    engine = TradeQualityEngine()
    
    quality = engine.determine_quality(96.0, "PASSED")
    assert quality == TradeQuality.A_PLUS
    
    quality = engine.determine_quality(88.0, "PASSED")
    assert quality == TradeQuality.A

    quality = engine.determine_quality(65.0, "FAILED")
    assert quality == TradeQuality.REJECT


def test_probability_engine() -> None:
    engine = HistoricalProbabilityEngine()
    
    # 1. Custom matching list
    setups = [
        {"strategy": "VWAP Bounce", "market_regime": "TRENDING_BULLISH", "is_winning_trade": True, "rr_ratio": 2.5},
        {"strategy": "VWAP Bounce", "market_regime": "TRENDING_BULLISH", "is_winning_trade": False, "rr_ratio": 2.5},
    ]
    prob = engine.estimate_probability("VWAP Bounce", "TRENDING_BULLISH", 30.0, setups)
    assert prob["win_probability"] == 0.5
    assert prob["expected_rr"] == 2.5

    # 2. Fallback baseline
    prob = engine.estimate_probability("VWAP Bounce", "TRENDING_BULLISH", 30.0, [])
    assert prob["win_probability"] == 0.72
    assert prob["expected_rr"] == 2.2


def test_recommendation_engine() -> None:
    engine = RecommendationEngine()
    
    opp = {"side": "BUY", "option": "24000 CE", "expiry": "CURRENT_WEEK"}
    snapshot = {"LTP": 24000.0, "ATR": 40.0}

    rec = engine.generate_recommendation(
        evidence_score=90.0,
        quality=TradeQuality.A,
        expected_rr=2.5,
        opportunity=opp,
        market_snapshot=snapshot,
    )
    assert rec["recommendation"] == DecisionRecommendation.BUY
    assert rec["direction"] == "LONG"
    assert rec["stop_loss_suggestion"] == 23940.0
    assert rec["target_suggestion"] == 24150.0


def test_explanation_generator() -> None:
    generator = ExplanationGenerator()
    
    reasons = generator.generate_explanation(
        recommendation=DecisionRecommendation.BUY,
        evidence_score=92.0,
        probability=0.83,
        contradictions=0,
        market_regime="TRENDING_BULLISH",
    )
    assert len(reasons) >= 3
    assert "92.0%" in reasons[0]


def test_decision_validator() -> None:
    validator = DecisionValidator()
    
    inputs = {
        "research_report": {},
        "debate_report": {},
        "opportunity": {},
        "strategy": "",
    }
    with pytest.raises(ValidationException):
        validator.validate_preconditions(inputs)

    with pytest.raises(ValidationException):
        validator.validate_recommendation("BUY", 120.0)


@pytest.mark.asyncio
async def test_decision_coordinator() -> None:
    rabbitmq = MagicMock()
    dlq = MagicMock()
    settings = MagicMock()
    
    repo = MagicMock()
    repo.save_session = AsyncMock()
    repo.update_session_status = AsyncMock()
    repo.save_decision_report = AsyncMock()
    repo.log_recommendation_history = AsyncMock()
    repo.log_decision_event = AsyncMock()
    repo.update_decision_statistics = AsyncMock()
    
    event_pub = MagicMock()
    event_pub.publish = AsyncMock()
    
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_client.set = AsyncMock()
    redis_mgr.client = redis_client

    coordinator = DecisionCoordinator(
        rabbitmq_manager=rabbitmq,
        dead_letter_repository=dlq,
        settings=settings,
        decision_repository=repo,
        event_publisher=event_pub,
        redis_manager=redis_mgr,
    )

    opp_id = uuid4()
    research = {"overall_research_confidence": 92.0, "supporting_evidence": []}
    debate = {"consensus": {"debate_outcome": "PASSED", "debate_strength": 85.0, "contradictions": 0}}
    snapshot = {"LTP": 24000.0, "ATR": 40.0, "MarketQuality": 85.0, "LiquidityScore": 80.0, "Volatility": 45.0}
    opportunity = {"side": "BUY", "score": 90.0, "option": "24000 CE", "expiry": "CURRENT_WEEK"}

    report = await coordinator.execute_evaluation(
        opportunity_id=opp_id,
        research_report=research,
        debate_report=debate,
        market_snapshot=snapshot,
        market_regime="TRENDING_BULLISH",
        strategy="VWAP Bounce",
        opportunity=opportunity,
    )

    assert isinstance(report, DecisionReport)
    assert coordinator.health.get_health_report()["status"] == "HEALTHY"


def test_api_endpoints() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend.app.modules.decision.api.router import router as decision_router
    from backend.app.core.dependency_injection.container import get_container
    
    app = FastAPI()
    app.include_router(decision_router)
    
    opp_id = uuid4()
    report = DecisionReport(
        decision_id=uuid4(),
        recommendation=DecisionRecommendation.BUY,
        confidence=90.0,
        quality=TradeQuality.A,
        probability=0.83,
        expected_rr=2.4,
        reasoning=[],
        timestamp=datetime.now(timezone.utc),
        direction="LONG",
        expected_holding_time="30m",
        expiry="CURRENT_WEEK",
        strike="24000 CE",
        entry_zone="0.0",
        stop_loss_suggestion=0.0,
        target_suggestion=0.0,
    )
    
    mock_container = MagicMock()
    mock_container.decision_coordinator._cache.get_latest_recommendation = AsyncMock(return_value=report.model_dump())
    mock_container.decision_repository.get_decision_statistics = AsyncMock(return_value={})
    
    app.dependency_overrides[get_container] = lambda: mock_container
    
    client = TestClient(app)
    
    # 1. GET /decision/current-decision
    res = client.get("/decision/current-decision")
    assert res.status_code == 200
    
    # 2. GET /decision/statistics
    res = client.get("/decision/statistics")
    assert res.status_code == 200
