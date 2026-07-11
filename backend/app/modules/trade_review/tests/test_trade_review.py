"""Comprehensive tests for the Trade Review Workspace & Approval Center."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.core.dependency_injection.container import Container
from backend.app.modules.trade_review.domain.entities import ReviewStatus
from backend.app.modules.trade_review.domain.exceptions import (
    ApprovalException,
    DuplicateActionException,
    WorkflowLockedException,
)
from backend.app.modules.trade_review.schemas.schemas import ApproveRequest, RejectRequest, WatchRequest, PaperRequest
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
        "expiry": "Weekly",
        "entry_price": 100.0,
        "stop_loss": 90.0,
        "target_price": 130.0,
        "probability": 0.84,
        "confidence": 0.96,
        "trade_quality": "A+",
        "strategy": "BullishEngulfing",
        "reason": "VWAP Bounce support",
    }


@pytest.mark.asyncio
async def test_create_and_approve_happy_path(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify manual approval happy path: CREATED -> PENDING -> APPROVED -> ARCHIVED."""
    container: Container = app.state.container
    manager = container.trade_review_session_manager
    action_service = container.trade_review_action_service

    # 1. Create workspace review session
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

    assert session.status == ReviewStatus.PENDING
    assert session.workspace is not None
    assert session.workspace.section_1_recommendation.recommendation == "BUY"

    # 2. Trader approves recommendation
    trader_id = uuid4()
    await action_service.approve_review(
        review_id=session.review_id,
        trader_id=trader_id,
        trader_ip="127.0.0.1",
    )

    # 3. Check session transitioned to archived
    archived = await manager.get_session(session.review_id)
    assert archived.status == ReviewStatus.ARCHIVED

    # Verify audit record exists
    audit_trail = await container.trade_review_audit_service.get_trail(session.review_id)
    assert len(audit_trail) >= 3
    assert any(a.action == "APPROVE" for a in audit_trail)


@pytest.mark.asyncio
async def test_manual_rejection(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify trader manual rejection: transitions to REJECTED then ARCHIVED."""
    container: Container = app.state.container
    manager = container.trade_review_session_manager
    action_service = container.trade_review_action_service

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

    # Trader rejects
    trader_id = uuid4()
    reason = "Risk-Reward does not align with my setup bias"
    await action_service.reject_review(
        review_id=session.review_id,
        reason=reason,
        trader_id=trader_id,
        trader_ip="127.0.0.1",
    )

    # Check status
    archived = await manager.get_session(session.review_id)
    assert archived.status == ReviewStatus.ARCHIVED
    assert archived.rejection_reason == reason


@pytest.mark.asyncio
async def test_watch_only_virtual_tracking(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify Watch-Only selection: no broker placement, tracked virtually."""
    container: Container = app.state.container
    manager = container.trade_review_session_manager
    action_service = container.trade_review_action_service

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
    await action_service.watch_review(
        review_id=session.review_id,
        trader_id=trader_id,
        trader_ip="127.0.0.1",
    )

    archived = await manager.get_session(session.review_id)
    assert archived.status == ReviewStatus.ARCHIVED

    # Check that virtual tracking keys were populated in Redis
    redis_client = container.redis_manager.client
    symbol = session.workspace.section_1_recommendation.instrument.upper()
    key = f"review:watch:tracking:{symbol}"
    raw = await redis_client.get(key)
    assert raw is not None


@pytest.mark.asyncio
async def test_paper_trade_mock_routing(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify Paper Trade routing: forwards orders to simulated paper broker connection."""
    container: Container = app.state.container
    manager = container.trade_review_session_manager
    action_service = container.trade_review_action_service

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
    await action_service.paper_review(
        review_id=session.review_id,
        trader_id=trader_id,
        trader_ip="127.0.0.1",
    )

    archived = await manager.get_session(session.review_id)
    assert archived.status == ReviewStatus.ARCHIVED


@pytest.mark.asyncio
async def test_workflow_lock_prevention(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify distributed action locks prevent double approval or concurrent replay."""
    container: Container = app.state.container
    manager = container.trade_review_session_manager
    action_service = container.trade_review_action_service
    lock_manager = container.trade_review_lock_manager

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

    # Acquire lock manually to simulate concurrent worker holding it
    await lock_manager.acquire_lock(session.correlation_id)

    # Now attempt to approve session
    trader_id = uuid4()
    with pytest.raises(WorkflowLockedException):
        await action_service.approve_review(
            review_id=session.review_id,
            trader_id=trader_id,
            trader_ip="127.0.0.1",
        )


@pytest.mark.asyncio
async def test_historical_replay(
    app,
    mock_risk_event,
    mock_recommendation,
) -> None:
    """Verify safe transition replaying without executing trades."""
    container: Container = app.state.container
    manager = container.trade_review_session_manager
    replay_proc = container.trade_review_replay_processor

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

    res = await replay_proc.replay_session(session)
    assert res["execution_bypassed"] is True
    assert res["final_status"] == ReviewStatus.PENDING


def test_api_endpoints(app, mock_risk_event, mock_recommendation) -> None:
    """Verify workspace REST API endpoints via TestClient."""
    client = TestClient(app)

    # 1. Fetch current pending review workspace (should be 404 since none exists yet)
    resp = client.get("/api/v1/trade-review/current")
    assert resp.status_code == 404

    # 2. Trigger creation by invoking session manager directly
    container: Container = app.state.container
    manager = container.trade_review_session_manager
    
    async def create():
        return await manager.create_session(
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

    import asyncio
    session = asyncio.run(create())

    # 3. Fetch current (should now return 200 OK)
    resp = client.get("/api/v1/trade-review/current")
    assert resp.status_code == 200
    data = resp.json()
    assert data["review_id"] == str(session.review_id)
    assert data["status"] == "PENDING"

    # 4. Post manual rejection
    reject_payload = {
        "review_id": str(session.review_id),
        "reason": "Avoid counter-trend entries bias match",
        "trader_ip": "192.168.1.100",
    }
    resp = client.post("/api/v1/trade-review/reject", json=reject_payload)
    assert resp.status_code == 200
    assert resp.json()["status"] == "SUCCESS"
