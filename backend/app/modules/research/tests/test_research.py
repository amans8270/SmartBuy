"""AI Orchestrator and Research Department unit and integration tests."""

from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4, UUID
import pytest

from backend.app.modules.research.domain.entities import Evidence, EvidenceGraph, ResearchReport, AgentStats
from backend.app.modules.research.domain.enums import ResearchStatus, AgentImportance
from backend.app.modules.research.domain.exceptions import ValidationException, SchedulerException
from backend.app.modules.research.agents.agents import (
    TrendAgent, MomentumAgent, PriceActionAgent, VolumeAgent, OptionsAgent,
    SmartMoneyAgent, LiquidityAgent, VolatilityAgent, SentimentAgent
)
from backend.app.modules.research.orchestrator.opportunity_analyzer import OpportunityAnalyzer
from backend.app.modules.research.orchestrator.agent_selection_engine import AgentSelectionEngine
from backend.app.modules.research.scheduler.task_scheduler import AITaskScheduler
from backend.app.modules.research.scheduler.execution_manager import AgentExecutionManager
from backend.app.modules.research.context.context_builder import ContextBuilder
from backend.app.modules.research.aggregator.evidence_aggregator import EvidenceAggregator
from backend.app.modules.research.conflict.conflict_resolution import ConflictResolutionEngine
from backend.app.modules.research.validator.research_validator import ResearchValidator
from backend.app.modules.research.report.report_builder import ResearchReportBuilder
from backend.app.modules.research.services.research_coordinator import AIOrchestrator


@pytest.fixture
def mock_llm() -> MagicMock:
    llm = MagicMock()
    llm.complete = AsyncMock(return_value="Strong bullish trend signs detected in derivatives PCR open interest.")
    llm.get_scoped_client = MagicMock(return_value=llm)
    return llm


def test_specialized_agents(mock_llm) -> None:
    agents = [
        TrendAgent(mock_llm),
        MomentumAgent(mock_llm),
        PriceActionAgent(mock_llm),
        VolumeAgent(mock_llm),
        OptionsAgent(mock_llm),
        SmartMoneyAgent(mock_llm),
        LiquidityAgent(mock_llm),
        VolatilityAgent(mock_llm),
        SentimentAgent(mock_llm),
    ]

    for agent in agents:
        assert agent.name in [
            "Trend AI", "Momentum AI", "Price Action AI", "Volume AI", "Options AI",
            "Smart Money AI", "Liquidity AI", "Volatility AI", "Sentiment AI"
        ]
        assert "You are" in agent.get_system_prompt()


@pytest.mark.asyncio
async def test_agent_produce_evidence(mock_llm) -> None:
    agent = TrendAgent(mock_llm)
    context = {"instrument": "NIFTY", "strategy": "VWAP Bounce"}
    ev = await agent.produce_evidence(context)
    
    assert isinstance(ev, Evidence)
    assert ev.agent == "Trend AI"
    assert ev.confidence == 90.0
    assert "bullish" in ev.finding.lower()
    assert agent.explain(ev) is not None
    assert agent.health()["status"] == "HEALTHY"


def test_opportunity_analyzer() -> None:
    analyzer = OpportunityAnalyzer()
    
    # 1. VWAP Bounce Reversion
    profile = analyzer.analyze_opportunity("VWAP Bounce", "TRENDING_BULLISH", 95.0)
    assert profile["category"] == "REVERSION"
    assert "Trend AI" in profile["required_domains"]
    assert profile["priority"] == "URGENT"

    # 2. Expiry Momentum
    profile = analyzer.analyze_opportunity("Expiry Momentum", "TRENDING_BULLISH", 85.0)
    assert profile["category"] == "MOMENTUM_EXPANSION"
    assert "Options AI" in profile["required_domains"]
    assert profile["priority"] == "NORMAL"


import asyncio


def test_agent_selection_engine() -> None:
    engine = AgentSelectionEngine()
    stats = {
        "Trend AI": AgentStats(agent_name="Trend AI", accuracy=0.95),
        "Volume AI": AgentStats(agent_name="Volume AI", accuracy=0.85),
    }

    # Verify dynamic sorting based on accuracy stats
    selected = engine.select_agents("unknown_strategy", ["Volume AI", "Trend AI"], stats)
    assert selected == ["Trend AI", "Volume AI"]


@pytest.mark.asyncio
async def test_task_scheduler_timeouts(mock_llm) -> None:
    scheduler = AITaskScheduler()
    
    # Simple slow execution agent
    agent = TrendAgent(mock_llm)
    agent.produce_evidence = AsyncMock(side_effect=asyncio.TimeoutError("Timeout"))

    with pytest.raises(SchedulerException):
        await scheduler.execute_workflow(
            agents=[agent],
            context={},
            timeout_seconds=0.01,
        )



def test_evidence_aggregator() -> None:
    aggregator = EvidenceAggregator()
    
    ev_a = Evidence(
        agent="Trend AI",
        finding="Bullish trend bias",
        confidence=90.0,
        weight=1.0,
        importance=AgentImportance.MEDIUM,
        reasoning="Bullish RSI details",
    )
    ev_b = Evidence(
        agent="Price Action AI",
        finding="Bearish reversal signs",
        confidence=80.0,
        weight=1.0,
        importance=AgentImportance.MEDIUM,
        reasoning="Bearish head and shoulders details",
    )

    graph = aggregator.aggregate_evidence([ev_a, ev_b])
    assert len(graph.nodes) == 2
    assert len(graph.edges) == 1
    assert graph.edges[0]["relation"] == "CONTRADICTS"


def test_conflict_resolution() -> None:
    engine = ConflictResolutionEngine()
    
    ev_a = Evidence(
        agent="Trend AI",
        finding="Bullish trend bias",
        confidence=90.0,
        weight=1.0,
        importance=AgentImportance.MEDIUM,
        reasoning="Bullish details",
    )
    ev_b = Evidence(
        agent="Price Action AI",
        finding="Bearish reversal signs",
        confidence=80.0,
        weight=1.0,
        importance=AgentImportance.MEDIUM,
        reasoning="Bearish details",
    )
    
    graph = EvidenceGraph(
        nodes=[],
        edges=[{"source": "Trend AI", "target": "Price Action AI", "relation": "CONTRADICTS"}]
    )
    
    stats = {
        "Trend AI": AgentStats(agent_name="Trend AI", accuracy=0.95),
        "Price Action AI": AgentStats(agent_name="Price Action AI", accuracy=0.80),
    }

    res = engine.resolve_conflicts([ev_a, ev_b], graph, stats, ["Trend AI", "Price Action AI"])
    
    assert len(res["contradictions"]) == 1
    assert "Resolved in favor of Trend AI" in res["contradictions"][0]
    assert res["overall_research_confidence"] > 80.0


def test_research_validator() -> None:
    validator = ResearchValidator()
    
    payload = {
        "opportunity_id": uuid4(),
        "selected_agents": ["Trend AI"],
        "evidence_graph": {"nodes": [], "edges": []},
        "supporting_evidence": [],
        "overall_research_confidence": 85.0,
        "summary": "Valid institutional evidence graph findings.",
    }
    
    # Valid report
    validator.validate_report_payload(payload, ["Trend AI"])

    # Violates non-prescriptive boundary: contains buy directives
    payload["summary"] = "We recommend buying this breakout immediately!"
    with pytest.raises(ValidationException):
        validator.validate_report_payload(payload, ["Trend AI"])


@pytest.mark.asyncio
async def test_orchestrator_coordination(mock_llm) -> None:
    rabbitmq = MagicMock()
    dlq = MagicMock()
    settings = MagicMock()
    
    repo = MagicMock()
    repo.save_session = AsyncMock()
    repo.update_session_status = AsyncMock()
    repo.save_evidence = AsyncMock()
    repo.save_graph = AsyncMock()
    repo.save_report = AsyncMock()
    repo.get_agent_stats = AsyncMock(return_value={})
    
    event_pub = MagicMock()
    event_pub.publish = AsyncMock()
    
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_client.set = AsyncMock()
    redis_mgr.client = redis_client

    orchestrator = AIOrchestrator(
        rabbitmq_manager=rabbitmq,
        dead_letter_repository=dlq,
        settings=settings,
        research_repository=repo,
        event_publisher=event_pub,
        redis_manager=redis_mgr,
        llm_client=mock_llm,
    )

    opp_id = uuid4()
    snapshot = {"LTP": 24000.0, "VWAP": 23990.0, "ADX": 40.0}

    report = await orchestrator.execute_research(
        opportunity_id=opp_id,
        instrument="NIFTY",
        option="24000 CE",
        strategy="VWAP Bounce",
        market_regime="TRENDING_BULLISH",
        score=92.0,
        market_snapshot=snapshot,
    )

    assert isinstance(report, ResearchReport)
    assert report.opportunity_id == opp_id
    assert report.overall_research_confidence >= 80.0
    assert orchestrator.health.get_health_report()["status"] == "HEALTHY"


def test_api_endpoints() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend.app.modules.research.api.router import router as research_router
    from backend.app.core.dependency_injection.container import get_container
    
    app = FastAPI()
    app.include_router(research_router)
    
    opp_id = uuid4()
    report = ResearchReport(
        report_id=uuid4(),
        opportunity_id=opp_id,
        selected_agents=["Trend AI"],
        evidence_graph=EvidenceGraph(nodes=[], edges=[]),
        supporting_evidence=[],
        contradictions=[],
        missing_evidence=[],
        overall_research_confidence=90.0,
        summary="Test report details.",
        created_at=datetime.now(timezone.utc),
    )
    
    mock_container = MagicMock()
    mock_container.research_repository.get_report = AsyncMock(return_value=report)
    mock_container.research_repository.get_agent_stats = AsyncMock(return_value={})
    mock_container.ai_orchestrator.health.get_health_report = MagicMock(return_value={"status": "HEALTHY"})
    
    app.dependency_overrides[get_container] = lambda: mock_container
    
    client = TestClient(app)
    
    # 1. GET /research/report/{opportunity_id}
    res = client.get(f"/research/report/{opp_id}")
    assert res.status_code == 200
    
    # 2. GET /research/agents/stats
    res = client.get("/research/agents/stats")
    assert res.status_code == 200

    # 3. GET /research/health
    res = client.get("/research/health")
    assert res.status_code == 200
    assert res.json() == {"status": "HEALTHY"}
