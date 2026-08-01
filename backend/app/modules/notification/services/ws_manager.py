"""WebSocket manager for single-user notifications."""

from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect
import structlog

from backend.app.modules.notification.domain.entities import Notification

logger = structlog.get_logger(__name__)


from starlette.websockets import WebSocketState


class ConnectionManager:
    """Manages active single-operator WebSocket connection for live notifications."""

    def __init__(self) -> None:
        self.active_connection: Optional[WebSocket] = None

    async def connect(self, websocket: WebSocket) -> None:
        """Accept connection, gracefully closing the existing active one if present."""
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()

        if self.active_connection is not None:
            logger.info("notification_ws_overwriting_connection")
            try:
                # Close the old connection gracefully
                await self.active_connection.close(code=1000, reason="New connection opened in another tab")
            except Exception:
                pass

        self.active_connection = websocket
        logger.info("notification_ws_connected")

    def disconnect(self) -> None:
        """Clear the active connection reference."""
        self.active_connection = None
        logger.info("notification_ws_disconnected")

    async def broadcast(self, notification: Notification) -> None:
        """Send notification JSON to active connection, handling disconnects."""
        if self.active_connection is None:
            return

        try:
            # Broadcast the model formatted as JSON
            payload = notification.model_dump(mode="json")
            await self.active_connection.send_json(payload)
        except (WebSocketDisconnect, Exception) as exc:
            logger.info("notification_ws_broadcast_failed_disconnecting", error=str(exc))
            # Clean up the dead connection
            self.active_connection = None
