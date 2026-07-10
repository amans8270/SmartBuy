"""Research department tests."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.app.modules.research.services.analyzers.momentum import MomentumAnalyzer
from backend.app.modules.research.services.analyzers.options_chain import OptionsChainAnalyzer
from backend.app.modules.research.services.analyzers.price_action import PriceActionAnalyzer
from backend.app.modules.research.services.analyzers.trend import TrendAnalyzer


@pytest.mark.asyncio
async def test_trend_analyzer_bullish_alignment() -> None:
    """Validate that when EMA 9 > 20 > 50, trend is classified as BULLISH."""
    analyzer = TrendAnalyzer()
    res = await analyzer.analyze({"EMA_9": 24000.0, "EMA_20": 23950.0, "EMA_50": 23900.0})
    assert res.direction == "BULLISH"
    assert res.ema_alignment == "bullish"


@pytest.mark.asyncio
async def test_trend_analyzer_bearish_alignment() -> None:
    """Validate that when EMA 9 < 20 < 50, trend is classified as BEARISH."""
    analyzer = TrendAnalyzer()
    res = await analyzer.analyze({"EMA_9": 23900.0, "EMA_20": 23950.0, "EMA_50": 24000.0})
    assert res.direction == "BEARISH"
    assert res.ema_alignment == "bearish"


@pytest.mark.asyncio
async def test_options_chain_pcr_bullish() -> None:
    """Validate that when Put OI > Call OI, PCR > 1.0 and sentiment is BULLISH."""
    analyzer = OptionsChainAnalyzer()
    res = await analyzer.analyze({"put_oi": 150000.0, "call_oi": 100000.0})
    assert res.pcr_value == 1.5
    assert res.pcr_value > 1.0


@pytest.mark.asyncio
async def test_momentum_analyzer_normal() -> None:
    """Validate momentum calculations."""
    analyzer = MomentumAnalyzer()
    res = await analyzer.analyze({"RSI": 50.0, "MACD_histogram": 0.5})
    assert res.rsi_value == 50.0
    assert res.macd_signal == 0.5
    assert res.overbought_oversold == "NORMAL"


@pytest.mark.asyncio
async def test_price_action_analyzer_bullish() -> None:
    """Validate price action structure breakouts."""
    analyzer = PriceActionAnalyzer()
    res = await analyzer.analyze({"current_price": 105.0, "prev_day_high": 100.0, "prev_day_low": 90.0})
    assert res.structure == "BULLISH"


@pytest.mark.asyncio
async def test_research_department_flow() -> None:
    """Validate overall research compilation flow."""
    from uuid import uuid4
    from backend.app.modules.research.services.department import ResearchDepartment
    from backend.app.shared.events.research import ResearchRequested

    redis_manager = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_manager.client = redis_client

    candle_repository = MagicMock()
    candle_repository.get_recent = AsyncMock(return_value=[])

    option_chain_repository = MagicMock()
    option_chain_repository.get_latest = AsyncMock(return_value=None)

    research_repository = MagicMock()
    research_repository.save = AsyncMock()

    event_publisher = MagicMock()
    event_publisher.publish = AsyncMock()

    dept = ResearchDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        candle_repository=candle_repository,
        option_chain_repository=option_chain_repository,
        research_repository=research_repository,
        event_publisher=event_publisher,
    )

    correlation_id = uuid4()
    event = ResearchRequested(
        correlation_id=correlation_id,
        symbol="NIFTY",
        timeframe="1M",
    )
    # Inject parameters to ensure deterministic bias
    event.payload["EMA_9"] = 24000.0
    event.payload["EMA_20"] = 23950.0
    event.payload["EMA_50"] = 23900.0
    event.payload["RSI"] = 70.0
    event.payload["pcr"] = 1.5
    event.payload["current_price"] = 24100.0
    event.payload["prev_day_high"] = 24000.0

    await dept.on_research_requested(event)

    assert research_repository.save.called
    saved_report = research_repository.save.call_args[0][0]
    assert saved_report.overall_bias == "BULLISH"
    assert saved_report.confidence_score == 100.0
    assert "EMA alignment is bullish" in saved_report.supporting_evidence
    assert event_publisher.publish.called


@pytest.mark.asyncio
async def test_research_router() -> None:
    """Validate research REST API router."""
    from uuid import uuid4
    from fastapi import HTTPException
    from backend.app.modules.research.api.router import get_research_report

    correlation_id = uuid4()
    mock_report = MagicMock()
    container = MagicMock()
    container.research_repository.get = AsyncMock(return_value=mock_report)

    res = await get_research_report(correlation_id, container)
    assert res == mock_report

    # Test 404 path
    container.research_repository.get = AsyncMock(return_value=None)
    with pytest.raises(HTTPException):
        await get_research_report(correlation_id, container)


@pytest.mark.asyncio
async def test_research_department_flow_bearish_redis() -> None:
    """Validate overall research compilation flow using mocked Redis and database repositories to test fallbacks."""
    from uuid import uuid4
    from datetime import date, datetime, UTC
    from backend.app.modules.market_data.domain.entities import OptionChainData, OptionData, Candle
    from backend.app.modules.research.services.department import ResearchDepartment
    from backend.app.shared.events.research import ResearchRequested

    # Mock Redis client get to return BEARISH indicators
    async def mock_redis_get(key: str) -> str | None:
        if "EMA_9" in key:
            return '{"value": 23900.0}'
        elif "EMA_20" in key:
            return '{"value": 23950.0}'
        elif "EMA_50" in key:
            return '{"value": 24000.0}'
        elif "RSI" in key:
            return '{"value": 30.0}'
        elif "MACD" in key:
            return '{"value": -1.0, "metadata": {"histogram": -0.5}}'
        elif "ATR" in key:
            return '{"value": 15.0}'
        return None

    redis_manager = MagicMock()
    redis_client = MagicMock()
    redis_client.get = mock_redis_get
    redis_manager.client = redis_client

    candle_repository = MagicMock()
    mock_candle = Candle(
        symbol="NIFTY",
        timeframe="1D",
        open=24000.0,
        high=24100.0,
        low=23900.0,
        close=24050.0,
        volume=1000,
        timestamp=datetime.now(UTC),
    )
    candle_repository.get_recent = AsyncMock(return_value=[mock_candle, mock_candle])

    option_chain_repository = MagicMock()
    mock_chain = OptionChainData(
        symbol="NIFTY",
        expiry=date(2026, 7, 10),
        strike_prices=[24000.0],
        calls=[OptionData(strike=24000.0, ce_price=150.0, ce_oi=1000, ce_volume=100)],
        puts=[OptionData(strike=24000.0, pe_price=150.0, pe_oi=500, pe_volume=100)],
        snapshot_timestamp=datetime.now(UTC),
        underlying_price=24000.0,
        pcr=0.5,
        atm_strike=24000.0,
    )
    option_chain_repository.get_latest = AsyncMock(return_value=mock_chain)

    research_repository = MagicMock()
    research_repository.save = AsyncMock()

    event_publisher = MagicMock()
    event_publisher.publish = AsyncMock()

    dept = ResearchDepartment(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        candle_repository=candle_repository,
        option_chain_repository=option_chain_repository,
        research_repository=research_repository,
        event_publisher=event_publisher,
    )

    correlation_id = uuid4()
    event = ResearchRequested(
        correlation_id=correlation_id,
        symbol="NIFTY",
        timeframe="1M",
    )
    # Direct ltp injection for price action matching bearish low breakout
    event.payload["current_price"] = 23800.0

    await dept.on_research_requested(event)

    assert research_repository.save.called
    saved_report = research_repository.save.call_args[0][0]
    assert saved_report.overall_bias == "BEARISH"
    assert saved_report.confidence_score == 100.0
    assert "EMA alignment is bearish" in saved_report.supporting_evidence
    assert event_publisher.publish.called


@pytest.mark.asyncio
async def test_research_repository() -> None:
    """Validate research repository save and get operations."""
    from uuid import uuid4
    from backend.app.modules.research.domain.entities import (
        ResearchReport,
        TrendResult,
        MomentumResult,
        OptionsResult,
        PriceActionResult,
    )
    from backend.app.modules.research.repositories.research_repository import ResearchRepository

    db_manager = MagicMock()
    session = AsyncMock()
    db_manager.session = MagicMock(return_value=session)
    session.__aenter__ = AsyncMock(return_value=session)
    session.__aexit__ = AsyncMock(return_value=None)

    repo = ResearchRepository(db_manager)
    report = ResearchReport(
        correlation_id=uuid4(),
        overall_bias="BULLISH",
        confidence_score=75.0,
        trend_analysis=TrendResult(direction="BULLISH", strength=50.0, ema_alignment="bullish"),
        momentum_analysis=MomentumResult(rsi_value=55.0, macd_signal=0.1, overbought_oversold="NORMAL"),
        options_analysis=OptionsResult(pcr_value=1.1, max_pain=24000.0, oi_concentration="puts"),
        price_action_analysis=PriceActionResult(structure="BULLISH", nearest_support=23900.0, nearest_resistance=24100.0),
        supporting_evidence=[],
        conflicting_evidence=[],
    )

    # Test save
    await repo.save(report)
    assert session.add.called
    assert session.commit.called

    # Test get (scalar)
    mock_record = MagicMock()
    mock_record.report_id = report.report_id
    mock_record.correlation_id = report.correlation_id
    mock_record.overall_bias = "BULLISH"
    mock_record.confidence_score = 75.0
    mock_record.trend_analysis = {"direction": "BULLISH", "strength": 50.0, "ema_alignment": "bullish"}
    mock_record.momentum_analysis = {"rsi_value": 55.0, "macd_signal": 0.1, "overbought_oversold": "NORMAL"}
    mock_record.options_analysis = {"pcr_value": 1.1, "max_pain": 24000.0, "oi_concentration": "puts"}
    mock_record.price_action_analysis = {"structure": "BULLISH", "nearest_support": 23900.0, "nearest_resistance": 24100.0}
    mock_record.supporting_evidence = []
    mock_record.conflicting_evidence = []
    mock_record.created_at = report.created_at

    result_mock = MagicMock()
    result_mock.scalar_one_or_none = MagicMock(return_value=mock_record)
    session.execute = AsyncMock(return_value=result_mock)

    fetched = await repo.get(report.correlation_id)
    assert fetched is not None
    assert fetched.overall_bias == "BULLISH"
