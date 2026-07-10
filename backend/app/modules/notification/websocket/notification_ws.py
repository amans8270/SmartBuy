"""Notification WebSocket streaming endpoint."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["notification-ws"])


@router.websocket("/ws/notifications")
async def ws_notifications(websocket: WebSocket) -> None:
    """Connect a single user browser tab to stream live notifications."""
    container = getattr(websocket.app.state, "container", None)
    if not container:
        await websocket.close(code=1008, reason="Container not found")
        return

    ws_manager = container.notification_ws_manager

    await ws_manager.connect(websocket)

    try:
        while True:
            # Notifications are read-only from server-to-client,
            # but keep connection alive by reading dummy/heartbeat messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect()
    except Exception as exc:
        logger.error("notification_ws_error", error=str(exc))
        ws_manager.disconnect()
