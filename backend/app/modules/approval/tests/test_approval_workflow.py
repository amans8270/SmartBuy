"""Comprehensive tests for the Trading Approval Workflow Engine."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config.settings import Settings
from backend.app.core.dependency_injection.container import Container
from backend.app.modules.approval.domain.entities import ApprovalStatus
from backend.app.modules.approval.domain.exceptions import (
    DuplicateApprovalException,
    ExpiredApprovalException,
    InvalidApprovalException,
    WorkflowLockedException,
)
from backend.app.modules.approval.schemas.schemas import ApproveRequest, RejectRequest
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.shared.events.risk import RiskApproved


@pytest.fixture
def mock_risk_event() -> RiskApproved:
    """Mock RiskApproved event."""
    return RiskApproved(
        correlation_id=uuid4(),
        symbol="NIFTY26JUL22000CE",
        direction="BUY",
        risk_score=1.5,
        risk_amount=25000.0,
        max_loss=500.0,
    )


@pytest.fixture
def mock_recommendation() -> dict:
    """Mock DecisionDepartment recommendation dictionary."""
    return {
        "recommendation_id": uuid4(),
        "symbol": "NIFTY26JUL22000CE",
        "direction": "BUY",
        "option_type": "CE",
        "strike_price": 22000.0,
        "expiry": "2026-07-26",
        "entry_price": 100.0,
        "stop_loss": 90.0,
        "target_price": 130.0,
        "probability": 0.75,
        "confidence": 0.8,
        "strategy": "BullishEngulfing",
        "reason": "Strong momentum support at moving average",
    }


@pytest.mark.asyncio
async def test_create_and_approve_happy_path(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify approval happy path: CREATED -> PENDING -> APPROVED -> ARCHIVED."""
    container: Container = app.state.container
    manager = container.approval_session_manager

    # 1. Create approval session
    session = await manager.create_session(
        correlation_id=mock_risk_event.correlation_id,
        symbol=mock_risk_event.symbol,
        direction=mock_risk_event.direction,
        risk_assessment={
            "risk_score": 1.5,
            "max_loss_amount": 500.0,
            "position_value": 25000.0,
            "calculated_quantity": 250,
            "checks": [{"name": "position_sizing", "passed": True}],
        },
        recommendation=mock_recommendation,
    )

    assert session.approval_id is not None
    assert session.status == ApprovalStatus.PENDING
    assert session.trade_card.instrument == "NIFTY26JUL22000CE"
    assert session.trade_card.suggested_stoploss == 90.0
    assert session.trade_card.suggested_target == 130.0

    # Verify audit trail records CREATED and PENDING
    trail = await container.approval_audit_service.get_trail(session.approval_id)
    assert len(trail) >= 2
    assert trail[0].action == ApprovalStatus.CREATED
    assert trail[1].action == ApprovalStatus.PENDING

    # 2. Approve session
    trader_id = uuid4()
    archived = await manager.approve_session(
        approval_id=session.approval_id,
        trader_id=trader_id,
        trader_ip="127.0.0.1",
    )

    assert archived.status == ApprovalStatus.ARCHIVED
    assert archived.approved_at is not None
    assert archived.approved_by == trader_id

    # Verify cache cleared
    cached = await container.approval_cache.get_session(session.approval_id)
    assert cached is None

    # Verify lock released
    locked = await container.workflow_lock_manager.is_locked(session.correlation_id)
    assert not locked


@pytest.mark.asyncio
async def test_approval_rejection(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify rejection flow: CREATED -> PENDING -> REJECTED -> ARCHIVED."""
    container: Container = app.state.container
    manager = container.approval_session_manager

    session = await manager.create_session(
        correlation_id=mock_risk_event.correlation_id,
        symbol=mock_risk_event.symbol,
        direction=mock_risk_event.direction,
        risk_assessment={
            "risk_score": 1.5,
            "max_loss_amount": 500.0,
            "position_value": 25000.0,
            "calculated_quantity": 250,
        },
        recommendation=mock_recommendation,
    )

    trader_id = uuid4()
    archived = await manager.reject_session(
        approval_id=session.approval_id,
        reason="Market sentiment flipped",
        trader_id=trader_id,
        trader_ip="127.0.0.1",
    )

    assert archived.status == ApprovalStatus.ARCHIVED
    assert archived.rejected_at is not None
    assert archived.rejection_reason == "Market sentiment flipped"

    # Verify cache cleared
    cached = await container.approval_cache.get_session(session.approval_id)
    assert cached is None


@pytest.mark.asyncio
async def test_approval_timeout(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify expiry timeout flow: CREATED -> PENDING -> EXPIRED -> ARCHIVED."""
    container: Container = app.state.container
    manager = container.approval_session_manager

    # Force short timeout for test
    container.settings.state_user_approval_timeout_seconds = 0.05

    session = await manager.create_session(
        correlation_id=mock_risk_event.correlation_id,
        symbol=mock_risk_event.symbol,
        direction=mock_risk_event.direction,
        risk_assessment={
            "risk_score": 1.5,
            "max_loss_amount": 500.0,
            "position_value": 25000.0,
            "calculated_quantity": 250,
        },
        recommendation=mock_recommendation,
    )

    # Let the timeout elapse
    await asyncio.sleep(0.06)

    # Run check timeouts
    await container.approval_timeout_service.check_timeouts()

    # Retrieve from repository
    updated = await container.approval_repository.get_session(session.approval_id)
    assert updated.status == ApprovalStatus.ARCHIVED
    assert updated.expired_at is not None


@pytest.mark.asyncio
async def test_single_trade_rule_enforcement(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify Single Trade Rule: active position causes auto-rejection of new sessions."""
    container: Container = app.state.container
    manager = container.approval_session_manager

    # Set mock active position
    container.position_manager.active_position = ActivePosition(
        correlation_id=uuid4(),
        symbol="BANKNIFTY26JUL48000CE",
        option_type="CE",
        strike_price=48000.0,
        entry_price=200.0,
        current_price=200.0,
        quantity=25,
        initial_stop_loss=170.0,
        current_stop_loss=170.0,
        target_1=250.0,
    )

    session = await manager.create_session(
        correlation_id=mock_risk_event.correlation_id,
        symbol=mock_risk_event.symbol,
        direction=mock_risk_event.direction,
        risk_assessment={
            "risk_score": 1.5,
            "max_loss_amount": 500.0,
            "position_value": 25000.0,
            "calculated_quantity": 250,
        },
        recommendation=mock_recommendation,
    )

    assert session.status == ApprovalStatus.ARCHIVED
    assert session.rejection_reason is not None
    assert "Single Trade Rule" in session.rejection_reason


@pytest.mark.asyncio
async def test_replay_reconstruction(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify ReplayProcessor reconstructs workflow history without side effects."""
    container: Container = app.state.container
    manager = container.approval_session_manager
    replay = container.replay_processor

    session = await manager.create_session(
        correlation_id=mock_risk_event.correlation_id,
        symbol=mock_risk_event.symbol,
        direction=mock_risk_event.direction,
        risk_assessment={
            "risk_score": 1.5,
            "max_loss_amount": 500.0,
            "position_value": 25000.0,
            "calculated_quantity": 250,
        },
        recommendation=mock_recommendation,
    )

    await manager.approve_session(
        approval_id=session.approval_id,
        trader_id=uuid4(),
    )

    history = await replay.reconstruct_workflow_history(mock_risk_event.correlation_id)
    assert len(history) >= 3
    actions = [h["action"] for h in history]
    assert ApprovalStatus.CREATED in actions
    assert ApprovalStatus.PENDING in actions
    assert ApprovalStatus.APPROVED in actions


def test_api_endpoints(app) -> None:
    """Verify approval REST API endpoints via TestClient."""
    client = TestClient(app)
    container: Container = app.state.container

    # Check /pending returns 404 if no session active
    resp = client.get("/api/v1/approval/pending")
    assert resp.status_code == 404

    # Check /status returns 404 if no session active
    resp = client.get("/api/v1/approval/status")
    assert resp.status_code == 404
