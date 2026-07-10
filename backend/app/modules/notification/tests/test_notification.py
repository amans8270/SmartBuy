"""Notification module tests."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi import WebSocketDisconnect
import pytest

from backend.app.modules.notification.domain.entities import Notification
from backend.app.modules.notification.domain.enums import NotificationPriority, NotificationType
from backend.app.modules.notification.repositories.notification_repository import NotificationRepository
from backend.app.modules.notification.services.event_mapper import EventMapper
from backend.app.modules.notification.services.ws_manager import ConnectionManager


class TestEventMapper:
    def setup_method(self) -> None:
        self.mapper = EventMapper()

    def test_event_mapper_decision_completed(self) -> None:
        # Create a mock DecisionCompleted event
        event = MagicMock()
        event.event_name = "DecisionCompleted"
        event.correlation_id = uuid4()
        event.payload = {
            "symbol": "NIFTY",
            "option_type": "CE",
            "reasoning": "NIFTY 24050 CE BUY signal detected. Confidence: 75%",
        }

        notification = self.mapper.map_event_to_notification(event)
        assert notification is not None
        assert notification.type == NotificationType.APPROVAL_REQUIRED
        assert notification.title == "Trade Awaiting Approval"
        assert "NIFTY" in notification.message
        assert "CE" in notification.message

    def test_event_mapper_ignores_ticks(self) -> None:
        event = MagicMock()
        event.event_name = "TickReceived"
        event.correlation_id = uuid4()
        event.payload = {
            "symbol": "NIFTY",
            "price": 24000.0,
        }
        notification = self.mapper.map_event_to_notification(event)
        assert notification is None


class TestWebSocketManager:
    @pytest.mark.asyncio
    async def test_ws_broadcast(self) -> None:
        manager = ConnectionManager()
        ws = AsyncMock()
        await manager.connect(ws)

        notification = Notification(
            type=NotificationType.USER_APPROVED,
            title="Test",
            message="Msg",
            priority=NotificationPriority.LOW,
        )

        await manager.broadcast(notification)
        ws.send_json.assert_called_once()

    @pytest.mark.asyncio
    async def test_ws_disconnect_handling(self) -> None:
        manager = ConnectionManager()
        ws = AsyncMock()
        # Mock send_json to raise WebSocketDisconnect
        ws.send_json.side_effect = WebSocketDisconnect("Disconnected")
        await manager.connect(ws)

        notification = Notification(
            type=NotificationType.USER_APPROVED,
            title="Test",
            message="Msg",
            priority=NotificationPriority.LOW,
        )

        # Broadcast should handle it gracefully and set connection to None
        await manager.broadcast(notification)
        assert manager.active_connection is None


class TestNotificationRepository:
    @pytest.mark.asyncio
    async def test_mark_read(self) -> None:
        # Mock database manager and connection sessions
        db_session = AsyncMock()
        db_session.execute = AsyncMock()
        db_session.commit = AsyncMock()

        db_manager = MagicMock()
        db_manager.session.return_value.__aenter__.return_value = db_session

        repo = NotificationRepository(db_manager)
        notification_id = uuid4()

        await repo.mark_as_read(notification_id)

        # Assert DB execute was called with update statement
        db_session.execute.assert_called_once()
        db_session.commit.assert_called_once()
