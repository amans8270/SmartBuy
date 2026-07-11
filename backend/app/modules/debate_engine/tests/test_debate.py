"""AI Debate Engine unit and integration tests."""

from datetime import datetime, timezone
import json
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4, UUID
import pytest

from backend.app.modules.debate_engine.domain.entities import (
    BullCase, BearCase, RiskCase, CounterEvidence, DebateConsensus, DebateReport
)
from backend.app.modules.debate_engine.domain.enums import DebateStatus, DebateOutcome
from backend.app.modules.debate_engine.domain.exceptions import ValidationException
from backend.app.modules.debate_engine.agents.agents import BullCaseAgent, BearCaseAgent, RiskCaseAgent
from backend.app.modules.debate_engine.evidence.counter_evidence_engine import CounterEvidenceEngine
from backend.app.modules.debate_engine.consensus.consensus_engine import ConsensusEngine
from backend.app.modules.debate_engine.validators.debate_validator import DebateValidator
from backend.app.modules.debate_engine.validators.report_builder import DebateReportBuilder
from backend.app.modules.debate_engine.services.debate_coordinator import DebateCoordinator


@pytest.fixture
def mock_llm() -> MagicMock:
    llm = MagicMock()
    # Mock json response
    llm.complete = AsyncMock(return_value=json.dumps({
        "confidence": 85.0,
        "arguments": ["Mocked argument detail"],
        "risks": ["Mocked risk warning detail"],
    }))
    return llm


@pytest.mark.asyncio
async def test_specialized_debate_agents(mock_llm) -> None:
    bull_agent = BullCaseAgent(mock_llm)
    bear_agent = BearCaseAgent(mock_llm)
    risk_agent = RiskCaseAgent(mock_llm)

    context = {"strategy": "VWAP Bounce"}
    
    bull_case = await bull_agent.build_bull_case(context)
    assert isinstance(bull_case, BullCase)
    assert bull_case.confidence == 85.0

    bear_case = await bear_agent.build_bear_case(context)
    assert isinstance(bear_case, BearCase)
    assert bear_case.confidence == 85.0

    risk_case = await risk_agent.build_risk_case(context)
    assert isinstance(risk_case, RiskCase)
    assert risk_case.confidence == 85.0


def test_counter_evidence_engine() -> None:
    engine = CounterEvidenceEngine()
    
    supporting = [
        {"agent": "Trend AI", "finding": "Bullish trend direction", "reasoning": "RSI shows divergence"}
    ]
    graph = {
        "nodes": [
            {"id": "Trend AI", "finding": "Bullish", "confidence": 90.0},
            {"id": "Price Action AI", "finding": "Bearish", "confidence": 80.0},
        ],
        "edges": [
            {"source": "Trend AI", "target": "Price Action AI", "relation": "CONTRADICTS"}
        ],
    }

    counter = engine.compile_counter_evidence(supporting, graph)
    assert len(counter) == 1
    assert counter[0].source_dimension == "Price Action AI"
    assert counter[0].contradiction_level == 80.0


def test_consensus_engine() -> None:
    engine = ConsensusEngine()
    
    bull = BullCase(confidence=90.0, arguments=["Bull case argument"])
    bear = BearCase(confidence=85.0, arguments=["Bear case argument"])
    risk = RiskCase(confidence=80.0, risks=["Risk warnings"])
    
    # 1. Multiple contradictions -> FAILED
    consensus = engine.evaluate_consensus(
        bull=bull, bear=bear, risk=risk,
        counter_evidence=[
            CounterEvidence(source_dimension="Price Action", original_finding="Bull", counter_finding="Bear", contradiction_level=80.0),
            CounterEvidence(source_dimension="Volume", original_finding="Bull", counter_finding="Bear", contradiction_level=80.0),
        ]
    )
    assert consensus.debate_outcome == DebateOutcome.FAILED
    
    # 2. Moderate cases -> WEAK
    consensus = engine.evaluate_consensus(
        bull=bull, bear=bear, risk=RiskCase(confidence=60.0),
        counter_evidence=[]
    )
    assert consensus.debate_outcome == DebateOutcome.WEAK


def test_debate_validator() -> None:
    validator = DebateValidator()
    
    # Missing required input keys
    payload = {
        "research_report": {},
        "opportunity": {},
    }
    with pytest.raises(ValidationException):
        validator.validate_debate_inputs(payload)

    # Invalid confidence values using mock objects
    class MockCase:
        def __init__(self, confidence):
            self.confidence = confidence

    bull = MockCase(-5.0)
    bear = MockCase(60.0)
    risk = MockCase(70.0)
    
    with pytest.raises(ValidationException):
        validator.validate_debate_cases(bull, bear, risk)



@pytest.mark.asyncio
async def test_debate_coordinator(mock_llm) -> None:
    rabbitmq = MagicMock()
    dlq = MagicMock()
    settings = MagicMock()
    
    repo = MagicMock()
    repo.save_session = AsyncMock()
    repo.update_session_status = AsyncMock()
    repo.save_bull_case = AsyncMock()
    repo.save_bear_case = AsyncMock()
    repo.save_risk_case = AsyncMock()
    repo.save_debate_report = AsyncMock()
    
    event_pub = MagicMock()
    event_pub.publish = AsyncMock()
    
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_client.set = AsyncMock()
    redis_mgr.client = redis_client

    coordinator = DebateCoordinator(
        rabbitmq_manager=rabbitmq,
        dead_letter_repository=dlq,
        settings=settings,
        debate_repository=repo,
        event_publisher=event_pub,
        redis_manager=redis_mgr,
        llm_client=mock_llm,
    )

    opp_id = uuid4()
    report = await coordinator.execute_debate(
        opportunity_id=opp_id,
        research_report={"supporting_evidence": []},
        evidence_graph={"nodes": [], "edges": []},
        market_snapshot={"LTP": 24000.0},
        market_regime="TRENDING_BULLISH",
        strategy="VWAP Bounce",
        opportunity={"instrument": "NIFTY"},
    )

    assert isinstance(report, DebateReport)
    assert coordinator.health.get_health_report()["status"] == "HEALTHY"


def test_api_endpoints() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend.app.modules.debate_engine.api.router import router as debate_router
    from backend.app.core.dependency_injection.container import get_container
    
    app = FastAPI()
    app.include_router(debate_router)
    
    opp_id = uuid4()
    report = DebateReport(
        debate_id=uuid4(),
        bull_case=BullCase(confidence=90.0, arguments=[]),
        bear_case=BearCase(confidence=70.0, arguments=[]),
        risk_case=RiskCase(confidence=60.0, risks=[]),
        counter_evidence=[],
        consensus=DebateConsensus(debate_outcome=DebateOutcome.PASSED, debate_strength=80.0, contradictions=0, remaining_uncertainty=30.0),
        timestamp=datetime.now(timezone.utc),
    )
    
    mock_container = MagicMock()
    mock_container.debate_repository.get_debate_report = AsyncMock(return_value=report)
    mock_container.debate_coordinator.health.get_health_report = MagicMock(return_value={"status": "HEALTHY"})
    
    app.dependency_overrides[get_container] = lambda: mock_container
    
    client = TestClient(app)
    
    # 1. GET /debate/report/{opportunity_id}
    res = client.get(f"/debate/report/{opp_id}")
    assert res.status_code == 200
    
    # 2. GET /debate/health
    res = client.get("/debate/health")
    assert res.status_code == 200
    assert res.json() == {"status": "HEALTHY"}
