"""AI Governor orchestrator tests."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from backend.app.core.state_machine.models import SystemState
from backend.app.modules.ai_governor.domain.enums import AIOperationalState
from backend.app.modules.ai_governor.services.governor import Governor
from backend.app.shared.events.strategy import SignalDetected


@pytest.mark.asyncio
async def test_governor_on_signal_detected() -> None:
    """Validate that on signal detection, governor initializes state transitions and requests research."""
    redis_manager = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value="invalid-json")
    redis_manager.client = redis_client

    state_machine = MagicMock()
    state_machine.initialize = AsyncMock()
    state_machine.transition_to = AsyncMock()
    state_machine.set_correlation_id = MagicMock()

    research_repo = MagicMock()
    recommendation_repo = MagicMock()
    regime_repo = MagicMock()
    mock_reg = MagicMock()
    mock_reg.regime = "trending_up"
    regime_repo.get_latest = AsyncMock(return_value=mock_reg)

    event_publisher = MagicMock()
    event_publisher.publish = AsyncMock()

    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        state_machine=state_machine,
        research_repository=research_repo,
        recommendation_repository=recommendation_repo,
        regime_repository=regime_repo,
        event_publisher=event_publisher,
    )

    correlation_id = uuid4()
    event = SignalDetected(
        correlation_id=correlation_id,
        symbol="NIFTY",
        timeframe="1M",
        signal_type="BUY_CE",
        ltp=24050.0,
        timestamp="2026-07-10T16:00:00Z",
    )

    await gov.on_signal_detected(event)

    workflow = gov.get_active_workflow()
    assert workflow is not None
    assert workflow.correlation_id == correlation_id
    assert workflow.ai_state == AIOperationalState.WAITING_FOR_RESEARCH

    assert state_machine.initialize.called
    assert state_machine.set_correlation_id.called
    state_machine.transition_to.assert_any_call(SystemState.SIGNAL_CANDIDATE, "SignalDetected", "governor")
    assert event_publisher.publish.called


@pytest.mark.asyncio
async def test_governor_on_research_completed() -> None:
    """Validate that when research completes, context updates and state machine transitions."""
    redis_manager = MagicMock()
    state_machine = MagicMock()
    state_machine.transition_to = AsyncMock()
    state_machine.set_correlation_id = MagicMock()

    research_repo = MagicMock()
    mock_report = MagicMock()
    research_repo.get = AsyncMock(return_value=mock_report)

    research_repository_mock = MagicMock()
    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        state_machine=state_machine,
        research_repository=research_repository_mock,
        recommendation_repository=MagicMock(),
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )
    # Inject report get mock
    gov._research_repository = research_repo

    correlation_id = uuid4()
    workflow_id = uuid4()
    context = MagicMock()
    context.correlation_id = correlation_id
    context.workflow_id = workflow_id
    gov._active_workflows[workflow_id] = context

    from backend.app.shared.events.research import ResearchCompleted
    event = ResearchCompleted(
        correlation_id=correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )

    await gov.on_research_completed(event)

    assert context.ai_state == AIOperationalState.DECISION_READY
    assert context.research_report == mock_report
    state_machine.transition_to.assert_any_call(SystemState.RESEARCH_COMPLETE, "ResearchCompleted", "governor")


@pytest.mark.asyncio
async def test_governor_on_decision_completed() -> None:
    """Validate that when decision completes, context updates and state machine transitions."""
    redis_manager = MagicMock()
    state_machine = MagicMock()
    state_machine.transition_to = AsyncMock()
    state_machine.set_correlation_id = MagicMock()

    recommendation_repo = MagicMock()
    mock_rec = MagicMock()
    recommendation_repo.get = AsyncMock(return_value=mock_rec)

    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=redis_manager,
        state_machine=state_machine,
        research_repository=MagicMock(),
        recommendation_repository=recommendation_repo,
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )

    correlation_id = uuid4()
    workflow_id = uuid4()
    context = MagicMock()
    context.correlation_id = correlation_id
    context.workflow_id = workflow_id
    gov._active_workflows[workflow_id] = context

    from backend.app.shared.events.decision import DecisionCompleted
    event = DecisionCompleted(
        correlation_id=correlation_id,
        session_id=str(uuid4()),
        opportunity_id=str(uuid4()),
        recommendation="BUY_CE",
        confidence=75.0,
        timestamp="2026-07-10T10:00:00Z",
    )

    await gov.on_decision_completed(event)

    assert context.ai_state == AIOperationalState.WAITING_FOR_APPROVAL
    assert context.recommendation == mock_rec
    state_machine.transition_to.assert_any_call(SystemState.DECISION_PENDING, "DecisionCompleted", "governor")


@pytest.mark.asyncio
async def test_governor_router() -> None:
    """Validate governor REST API router."""
    from fastapi import HTTPException
    from backend.app.modules.ai_governor.api.router import get_active_workflow

    mock_workflow = MagicMock()
    container = MagicMock()
    container.governor_service.get_active_workflow = MagicMock(return_value=mock_workflow)

    res = await get_active_workflow(container)
    assert res == mock_workflow

    # Test 404 path
    container.governor_service.get_active_workflow = MagicMock(return_value=None)
    with pytest.raises(HTTPException):
        await get_active_workflow(container)


@pytest.mark.asyncio
async def test_governor_on_research_completed_missing_context() -> None:
    """Validate early exit on research completion if context is missing."""
    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        state_machine=MagicMock(),
        research_repository=MagicMock(),
        recommendation_repository=MagicMock(),
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )
    from backend.app.shared.events.research import ResearchCompleted
    event = ResearchCompleted(
        correlation_id=uuid4(),
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    await gov.on_research_completed(event)


@pytest.mark.asyncio
async def test_governor_on_decision_completed_missing_context() -> None:
    """Validate early exit on decision completion if context is missing."""
    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        state_machine=MagicMock(),
        research_repository=MagicMock(),
        recommendation_repository=MagicMock(),
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )
    from backend.app.shared.events.decision import DecisionCompleted
    event = DecisionCompleted(
        correlation_id=uuid4(),
        session_id=str(uuid4()),
        opportunity_id=str(uuid4()),
        recommendation="BUY_CE",
        confidence=75.0,
        timestamp="2026-07-10T10:00:00Z",
    )
    await gov.on_decision_completed(event)


@pytest.mark.asyncio
async def test_governor_on_research_completed_report_none() -> None:
    """Validate early exit if research report fetches as None."""
    research_repo = MagicMock()
    research_repo.get = AsyncMock(return_value=None)

    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        state_machine=MagicMock(),
        research_repository=research_repo,
        recommendation_repository=MagicMock(),
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )

    correlation_id = uuid4()
    workflow_id = uuid4()
    context = MagicMock()
    context.correlation_id = correlation_id
    context.workflow_id = workflow_id
    gov._active_workflows[workflow_id] = context

    from backend.app.shared.events.research import ResearchCompleted
    event = ResearchCompleted(
        correlation_id=correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )
    await gov.on_research_completed(event)


@pytest.mark.asyncio
async def test_governor_on_decision_completed_rec_none() -> None:
    """Validate early exit if recommendation fetches as None."""
    rec_repo = MagicMock()
    rec_repo.get = AsyncMock(return_value=None)

    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        state_machine=MagicMock(),
        research_repository=MagicMock(),
        recommendation_repository=rec_repo,
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )

    correlation_id = uuid4()
    workflow_id = uuid4()
    context = MagicMock()
    context.correlation_id = correlation_id
    context.workflow_id = workflow_id
    gov._active_workflows[workflow_id] = context

    from backend.app.shared.events.decision import DecisionCompleted
    event = DecisionCompleted(
        correlation_id=correlation_id,
        session_id=str(uuid4()),
        opportunity_id=str(uuid4()),
        recommendation="BUY_CE",
        confidence=75.0,
        timestamp="2026-07-10T10:00:00Z",
    )
    await gov.on_decision_completed(event)


@pytest.mark.asyncio
async def test_governor_on_research_completed_exception() -> None:
    """Validate governor exception handling on research completed."""
    research_repo = MagicMock()
    # Raise exception
    research_repo.get = AsyncMock(side_effect=Exception("Database connection failed"))

    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        state_machine=MagicMock(),
        research_repository=research_repo,
        recommendation_repository=MagicMock(),
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )

    correlation_id = uuid4()
    workflow_id = uuid4()
    context = MagicMock()
    context.correlation_id = correlation_id
    gov._active_workflows[workflow_id] = context

    from backend.app.shared.events.research import ResearchCompleted
    event = ResearchCompleted(
        correlation_id=correlation_id,
        symbol="NIFTY",
        analyses_completed=["trend"],
        overall_signal="BULLISH",
        overall_confidence=75.0,
    )

    with pytest.raises(Exception):
        await gov.on_research_completed(event)


@pytest.mark.asyncio
async def test_governor_on_decision_completed_exception() -> None:
    """Validate governor exception handling on decision completed."""
    rec_repo = MagicMock()
    # Raise exception
    rec_repo.get = AsyncMock(side_effect=Exception("Database connection failed"))

    gov = Governor(
        rabbitmq_manager=MagicMock(),
        dead_letter_repository=MagicMock(),
        settings=MagicMock(),
        redis_manager=MagicMock(),
        state_machine=MagicMock(),
        research_repository=MagicMock(),
        recommendation_repository=rec_repo,
        regime_repository=MagicMock(),
        event_publisher=MagicMock(),
    )

    correlation_id = uuid4()
    workflow_id = uuid4()
    context = MagicMock()
    context.correlation_id = correlation_id
    gov._active_workflows[workflow_id] = context

    from backend.app.shared.events.decision import DecisionCompleted
    event = DecisionCompleted(
        correlation_id=correlation_id,
        session_id=str(uuid4()),
        opportunity_id=str(uuid4()),
        recommendation="BUY_CE",
        confidence=75.0,
        timestamp="2026-07-10T10:00:00Z",
    )

    with pytest.raises(Exception):
        await gov.on_decision_completed(event)
