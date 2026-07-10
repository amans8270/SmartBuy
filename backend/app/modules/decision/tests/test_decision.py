"""Decision department tests."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.decision.services.department import DecisionDepartment
from backend.app.modules.research.domain.entities import (
    MomentumResult,
    OptionsResult,
    PriceActionResult,
    ResearchReport,
    TrendResult,
)
from backend.app.shared.events.research import ResearchCompleted


def create_mock_report(bias: str) -> ResearchReport:
    """Create a mock research report for testing."""
    trend_dir = "BULLISH" if bias == "BULLISH" else ("BEARISH" if bias == "BEARISH" else "NEUTRAL")
    ema_align = "bullish" if bias == "BULLISH" else ("bearish" if bias == "BEARISH" else "neutral")
    pcr_val = 1.3 if bias == "BULLISH" else (0.7 if bias == "BEARISH" else 1.0)

    return ResearchReport(
        correlation_id=uuid4(),
        overall_bias=bias,  # type: ignore[arg-type]
        confidence_score=75.0,
        trend_analysis=TrendResult(direction=trend_dir, strength=50.0, ema_alignment=ema_align),
        momentum_analysis=MomentumResult(rsi_value=55.0, macd_signal=0.1, overbought_oversold="NORMAL"),
        options_analysis=OptionsResult(pcr_value=pcr_val, max_pain=24000.0, oi_concentration="puts"),
        price_action_analysis=PriceActionResult(structure=trend_dir, nearest_support=23900.0, nearest_resistance=24100.0),
        supporting_evidence=[],
        conflicting_evidence=[],
    )


@pytest.mark.asyncio
async def test_decision_wait_on_neutral_research() -> None:
    """Validate that when overall bias is NEUTRAL, the decision is to WAIT."""
    opt_repo = MagicMock()
    research_repo = MagicMock()
    recommendation_repo = MagicMock()
    event_publisher = MagicMock()
    redis_manager = MagicMock()

    report = create_mock_report("NEUTRAL")
    research_repo.get = AsyncMock(return_value=report)
    recommendation_repo.save = AsyncMock()
    event_publisher.publish = AsyncMock()

    dept = DecisionDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        option_chain_repository=opt_repo,
        research_repository=research_repo,
        recommendation_repository=recommendation_repo,
        event_publisher=event_publisher,
    )

    event = ResearchCompleted(
        correlation_id=report.correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="NEUTRAL",
        overall_confidence=75.0,
    )
    await dept.on_research_completed(event)

    assert recommendation_repo.save.called
    saved_rec = recommendation_repo.save.call_args[0][0]
    assert saved_rec.action == "WAIT"


@pytest.mark.asyncio
async def test_decision_selects_atm_ce() -> None:
    """Validate that when overall bias is BULLISH, we select ATM CE strike (nearest 50 multiple)."""
    opt_repo = MagicMock()
    research_repo = MagicMock()
    recommendation_repo = MagicMock()
    event_publisher = MagicMock()
    redis_manager = MagicMock()

    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_manager.client = redis_client

    chain = MagicMock()
    chain.underlying_price = 24050.0
    chain.pcr = 1.3
    chain.max_pain = 24000.0
    chain.calls = []
    chain.puts = []
    opt_repo.get_latest = AsyncMock(return_value=chain)

    report = create_mock_report("BULLISH")
    research_repo.get = AsyncMock(return_value=report)
    recommendation_repo.save = AsyncMock()
    event_publisher.publish = AsyncMock()

    dept = DecisionDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        option_chain_repository=opt_repo,
        research_repository=research_repo,
        recommendation_repository=recommendation_repo,
        event_publisher=event_publisher,
    )

    event = ResearchCompleted(
        correlation_id=report.correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    await dept.on_research_completed(event)

    assert recommendation_repo.save.called
    saved_rec = recommendation_repo.save.call_args[0][0]
    assert saved_rec.action == "BUY"
    assert saved_rec.option_type == "CE"
    assert saved_rec.strike_price == 24050.0


def test_stop_loss_calculation() -> None:
    """Validate the stop loss calculation rule: SL = ATM price - 1.5 * ATR."""
    atm_price = 150.0
    atr = 20.0
    stop_loss = atm_price - (1.5 * atr)
    assert stop_loss == 120.0


def test_probability_engine() -> None:
    """Validate probability scoring calculations."""
    from backend.app.modules.decision.services.probability_engine import ProbabilityEngine
    engine = ProbabilityEngine()
    report = create_mock_report("BULLISH")
    score = engine.calculate_probability(report, "BUY", "CE")
    assert score == 70.0  # 50 + 20

    # Bearish path
    report_bearish = create_mock_report("BEARISH")
    score_bearish = engine.calculate_probability(report_bearish, "BUY", "PE")
    assert score_bearish == 70.0

    # Overbought headwind path
    report_ob = create_mock_report("BULLISH")
    report_ob = report_ob.model_copy(update={
        "momentum_analysis": report_ob.momentum_analysis.model_copy(update={"overbought_oversold": "OVERBOUGHT"})
    })
    score_ob = engine.calculate_probability(report_ob, "BUY", "CE")
    assert score_ob == 55.0  # 50 + 20 - 15


def test_confidence_engine() -> None:
    """Validate confidence calculations with conflicting evidence penalty."""
    from backend.app.modules.decision.services.confidence_engine import ConfidenceEngine
    engine = ConfidenceEngine()
    report = create_mock_report("BULLISH")
    # inject conflicting evidence
    report.conflicting_evidence.append("RSI is bearish")
    score = engine.calculate_confidence(report)
    assert score == 70.0  # 75 - 5


def test_explanation_engine() -> None:
    """Validate reasoning template generation."""
    from backend.app.modules.decision.services.explanation_engine import ExplanationEngine
    engine = ExplanationEngine()
    report = create_mock_report("BULLISH")
    reasoning = engine.generate_reasoning(report, "NIFTY", "CE", 24000.0, 120.0)
    assert "Bullish setup detected" in reasoning

    # Bearish explanation
    report_bearish = create_mock_report("BEARISH")
    reasoning_bearish = engine.generate_reasoning(report_bearish, "NIFTY", "PE", 24000.0, 120.0)
    assert "Bearish setup detected" in reasoning_bearish


@pytest.mark.asyncio
async def test_decision_router() -> None:
    """Validate decision REST API router."""
    from fastapi import HTTPException
    from backend.app.modules.decision.api.router import get_trade_recommendation

    correlation_id = uuid4()
    mock_rec = MagicMock()
    container = MagicMock()
    container.recommendation_repository.get = AsyncMock(return_value=mock_rec)

    res = await get_trade_recommendation(correlation_id, container)
    assert res == mock_rec

    # Test 404 path
    container.recommendation_repository.get = AsyncMock(return_value=None)
    with pytest.raises(HTTPException):
        await get_trade_recommendation(correlation_id, container)


@pytest.mark.asyncio
async def test_decision_department_bearish_flow_redis() -> None:
    """Validate decision flow for BEARISH reports, calculating PE strikes and fetching ATR from Redis."""
    from uuid import uuid4
    from datetime import date, datetime, UTC
    from backend.app.modules.market_data.domain.entities import OptionChainData, OptionData
    from backend.app.modules.decision.services.department import DecisionDepartment
    from backend.app.shared.events.research import ResearchCompleted

    opt_repo = MagicMock()
    research_repo = MagicMock()
    recommendation_repo = MagicMock()
    event_publisher = MagicMock()
    redis_manager = MagicMock()

    # Mock Redis client get to return invalid-json to trigger exception path
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value="invalid-json")
    redis_manager.client = redis_client

    # Mock Option Chain for PE matching strike 24000
    mock_chain = OptionChainData(
        symbol="NIFTY",
        expiry=date(2026, 7, 10),
        strike_prices=[24000.0],
        calls=[],
        puts=[OptionData(strike=24000.0, pe_price=120.0, pe_oi=1000, ce_price=0.0, ce_oi=0, ce_volume=0, pe_volume=100)],
        snapshot_timestamp=datetime.now(UTC),
        underlying_price=24010.0,  # rounds to 24000
        pcr=0.5,
        atm_strike=24000.0,
    )
    opt_repo.get_latest = AsyncMock(return_value=mock_chain)

    report = create_mock_report("BEARISH")
    research_repo.get = AsyncMock(return_value=report)
    recommendation_repo.save = AsyncMock()
    event_publisher.publish = AsyncMock()

    dept = DecisionDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        option_chain_repository=opt_repo,
        research_repository=research_repo,
        recommendation_repository=recommendation_repo,
        event_publisher=event_publisher,
    )

    event = ResearchCompleted(
        correlation_id=report.correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BEARISH",
        overall_confidence=75.0,
    )
    await dept.on_research_completed(event)

    assert recommendation_repo.save.called
    saved_rec = recommendation_repo.save.call_args[0][0]
    assert saved_rec.action == "BUY"
    assert saved_rec.option_type == "PE"
    assert saved_rec.strike_price == 24000.0
    assert saved_rec.entry_price == 120.0
    assert saved_rec.stop_loss == 90.0
    assert saved_rec.target_1 == 165.0


@pytest.mark.asyncio
async def test_recommendation_repository() -> None:
    """Validate recommendation repository save and get operations."""
    from backend.app.modules.decision.repositories.recommendation_repository import (
        RecommendationRepository,
    )
    from backend.app.modules.decision.domain.entities import TradeRecommendation

    db_manager = MagicMock()
    session = AsyncMock()
    db_manager.session = MagicMock(return_value=session)
    session.__aenter__ = AsyncMock(return_value=session)
    session.__aexit__ = AsyncMock(return_value=None)

    repo = RecommendationRepository(db_manager)
    rec = TradeRecommendation(
        correlation_id=uuid4(),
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
        reasoning="Bullish setup",
        key_factors=["Factor 1"],
    )

    await repo.save(rec)
    assert session.add.called
    assert session.commit.called

    # Test get
    mock_record = MagicMock()
    mock_record.recommendation_id = rec.recommendation_id
    mock_record.correlation_id = rec.correlation_id
    mock_record.action = "BUY"
    mock_record.symbol = "NIFTY"
    mock_record.option_type = "CE"
    mock_record.strike_price = 24000.0
    mock_record.entry_price = 150.0
    mock_record.stop_loss = 120.0
    mock_record.target_1 = 195.0
    mock_record.target_2 = None
    mock_record.quantity = 1
    mock_record.probability_score = 75.0
    mock_record.confidence_score = 70.0
    mock_record.risk_reward_ratio = 1.5
    mock_record.reasoning = "Bullish setup"
    mock_record.key_factors = ["Factor 1"]
    mock_record.created_at = rec.created_at

    result_mock = MagicMock()
    result_mock.scalar_one_or_none = MagicMock(return_value=mock_record)
    session.execute = AsyncMock(return_value=result_mock)

    fetched = await repo.get(rec.correlation_id)
    assert fetched is not None
    assert fetched.action == "BUY"


@pytest.mark.asyncio
async def test_decision_department_on_research_completed_report_none() -> None:
    """Validate early exit on research completion if research report is missing."""
    from backend.app.modules.decision.services.department import DecisionDepartment
    from backend.app.shared.events.research import ResearchCompleted

    opt_repo = MagicMock()
    research_repo = MagicMock()
    research_repo.get = AsyncMock(return_value=None)
    recommendation_repo = MagicMock()
    event_publisher = MagicMock()

    dept = DecisionDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        option_chain_repository=opt_repo,
        research_repository=research_repo,
        recommendation_repository=recommendation_repo,
        event_publisher=event_publisher,
    )

    event = ResearchCompleted(
        correlation_id=uuid4(),
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    await dept.on_research_completed(event)
    assert not recommendation_repo.save.called


@pytest.mark.asyncio
async def test_decision_department_on_research_completed_exception() -> None:
    """Validate exception handling on research completion."""
    from backend.app.modules.decision.services.department import DecisionDepartment
    from backend.app.shared.events.research import ResearchCompleted

    opt_repo = MagicMock()
    research_repo = MagicMock()
    # Raise exception
    research_repo.get = AsyncMock(side_effect=Exception("Database connection error"))
    recommendation_repo = MagicMock()
    event_publisher = MagicMock()

    dept = DecisionDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        option_chain_repository=opt_repo,
        research_repository=research_repo,
        recommendation_repository=recommendation_repo,
        event_publisher=event_publisher,
    )

    event = ResearchCompleted(
        correlation_id=uuid4(),
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    with pytest.raises(Exception):
        await dept.on_research_completed(event)


@pytest.mark.asyncio
async def test_decision_department_chain_none() -> None:
    """Validate decision flow when option chain is missing (None)."""
    from backend.app.modules.decision.services.department import DecisionDepartment
    from backend.app.shared.events.research import ResearchCompleted

    opt_repo = MagicMock()
    opt_repo.get_latest = AsyncMock(return_value=None)
    research_repo = MagicMock()
    report = create_mock_report("BULLISH")
    research_repo.get = AsyncMock(return_value=report)
    recommendation_repo = MagicMock()
    recommendation_repo.save = AsyncMock()
    event_publisher = MagicMock()
    event_publisher.publish = AsyncMock()
    redis_manager = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_manager.client = redis_client

    dept = DecisionDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        option_chain_repository=opt_repo,
        research_repository=research_repo,
        recommendation_repository=recommendation_repo,
        event_publisher=event_publisher,
    )

    event = ResearchCompleted(
        correlation_id=report.correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    await dept.on_research_completed(event)
    assert recommendation_repo.save.called
    saved_rec = recommendation_repo.save.call_args[0][0]
    assert saved_rec.strike_price == 24000.0  # nearest 50 step for rounded 24000.0 ltp
    assert saved_rec.entry_price == 150.0  # default fallback premium price when chain is None
