"""Integration tests for master API routing and human approvals."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi import status
from fastapi.testclient import TestClient
import pytest

from backend.app.core.dependency_injection.container import get_container
from backend.app.core.state_machine.models import SystemState
from backend.app.main import create_application
from backend.app.modules.ai_governor.domain.context import WorkflowContext
from backend.app.modules.ai_governor.domain.enums import AIOperationalState
from backend.app.modules.decision.domain.entities import TradeRecommendation


@pytest.fixture
def api_fixtures():
    """Setup app, test client, and mock container."""
    # Create mocked dependencies to bypass database, MQ, and Redis connections
    mock_container = MagicMock()
    mock_container.event_publisher = MagicMock()
    mock_container.event_publisher.publish = AsyncMock()

    # Approval mocks
    mock_container.approval_repository = MagicMock()
    mock_container.approval_repository.get_pending_session = AsyncMock(return_value=None)
    mock_container.approval_session_manager = MagicMock()

    # Governor mocks
    mock_container.governor = MagicMock()
    mock_container.governor.get_active_workflow = MagicMock(return_value=None)

    # State Machine mocks
    mock_container.state_machine = MagicMock()
    mock_container.state_machine.get_current_state = MagicMock(
        return_value=SystemState.MARKET_ANALYSIS
    )

    # Position Manager mocks
    mock_container.position_manager = MagicMock()
    mock_container.position_manager.get_active_position = MagicMock(return_value=None)

    # Configure application
    from backend.app.api.dependencies import get_current_user
    from backend.app.modules.auth.domain.entities import User
    from backend.app.modules.auth.domain.enums import UserRole
    from datetime import datetime, UTC
    now = datetime.now(UTC)
    mock_user = User(
        id=uuid4(),
        email="trader@smartbuy.local",
        username="trader",
        role=UserRole.TRADER,
        is_active=True,
        created_at=now,
        updated_at=now,
    )

    app = create_application()
    app.dependency_overrides[get_container] = lambda: mock_container
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.state.container = mock_container

    client = TestClient(app)

    # Trigger route compilation by hitting openapi endpoint
    client.get("/openapi.json")

    return client, mock_container


def test_approval_pending_404_when_idle(api_fixtures) -> None:
    client, container = api_fixtures
    container.approval_repository.get_pending_session = AsyncMock(return_value=None)

    response = client.get("/api/v1/approval/pending")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_approval_rejects_invalid_state(api_fixtures) -> None:
    client, container = api_fixtures
    approval_id = uuid4()

    from backend.app.modules.approval.domain.exceptions import ApprovalException
    container.approval_session_manager.approve_session = AsyncMock(
        side_effect=ApprovalException("Workflow is not awaiting approval")
    )

    response = client.post("/api/v1/approval/approve", json={"approval_id": str(approval_id)})
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Workflow is not awaiting approval" in response.json()["detail"]


def test_approval_publishes_event(api_fixtures) -> None:
    client, container = api_fixtures
    approval_id = uuid4()
    correlation_id = uuid4()

    mock_archived = MagicMock()
    mock_archived.approval_id = approval_id
    mock_archived.correlation_id = correlation_id
    mock_archived.status = "APPROVED"

    container.approval_session_manager.approve_session = AsyncMock(return_value=mock_archived)

    # Hit approve
    response = client.post("/api/v1/approval/approve", json={"approval_id": str(approval_id)})
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["success"] is True
    assert response.json()["data"]["approval_id"] == str(approval_id)


def _get_all_paths(routes_list) -> list[str]:
    paths = []
    for r in routes_list:
        if hasattr(r, "path"):
            paths.append(r.path)
        # Check if it is an _IncludedRouter
        if type(r).__name__ == '_IncludedRouter':
            prefix = ""
            if hasattr(r, "include_context") and r.include_context:
                prefix = r.include_context.prefix or ""
            
            router = getattr(r, "original_router", None) or getattr(r.include_context, "included_router", None)
            if router and hasattr(router, "routes"):
                sub_paths = _get_all_paths(router.routes)
                for p in sub_paths:
                    paths.append(prefix + p)
        elif hasattr(r, "routes"):
            paths.extend(_get_all_paths(r.routes))
        elif hasattr(r, "app") and hasattr(r.app, "routes"):
            paths.extend(_get_all_paths(r.app.routes))
    return paths


def test_all_routers_are_included(api_fixtures) -> None:
    client, _ = api_fixtures
    app = client.app
    paths = _get_all_paths(app.routes)

    # Verify key prefixes exist
    assert any(path.startswith("/api/v1/market") for path in paths)
    assert any(path.startswith("/api/v1/settings") for path in paths)
    assert any(path.startswith("/api/v1/constitution") for path in paths)
    assert any(path.startswith("/api/v1/indicators") for path in paths)
    assert any(path.startswith("/api/v1/research") for path in paths)
    assert any(path.startswith("/api/v1/decision") for path in paths)
    assert any(path.startswith("/api/v1/risk") for path in paths)
    assert any(path.startswith("/api/v1/position") for path in paths)
    assert any(path.startswith("/api/v1/replay") for path in paths)


def test_websocket_paths_exist(api_fixtures) -> None:
    client, _ = api_fixtures
    app = client.app
    paths = _get_all_paths(app.routes)

    # Check WebSocket endpoints are registered directly on app root
    assert "/ws/position" in paths
    assert "/ws/notifications" in paths
    assert "/ws/market/{symbol}" in paths
    assert "/ws/mentor/{session_id}" in paths
    assert "/ws/replay/{session_id}" in paths
