"""Position WebSocket for live P&L streaming."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import structlog

from backend.app.modules.position.domain.entities import ActivePosition

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["position-ws"])


from starlette.websockets import WebSocketState


class PositionWSManager:
    """Manages WebSocket connections for position streaming."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """Accept a new position stream connection."""
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        if websocket not in self._connections:
            self._connections.append(websocket)
        logger.info("position_ws_connected", count=len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a position stream connection."""
        if websocket in self._connections:
            self._connections.remove(websocket)
        logger.info("position_ws_disconnected", count=len(self._connections))

    async def broadcast_position(self, position: ActivePosition) -> None:
        """Send position update to all connected clients."""
        if not self._connections:
            return
        payload = position.model_dump(mode="json")
        disconnected: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_json(payload)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            if ws in self._connections:
                self._connections.remove(ws)


# Global manager instance
position_ws_manager = PositionWSManager()


@router.websocket("/ws/position")
async def ws_position(websocket: WebSocket) -> None:
    """Stream live position updates."""
    await position_ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        position_ws_manager.disconnect(websocket)
    except Exception as exc:
        logger.error("position_ws_error", error=str(exc))
        position_ws_manager.disconnect(websocket)
