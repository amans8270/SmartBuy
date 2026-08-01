"""WebSocket broadcaster streaming real-time execution status and fill updates."""

from __future__ import annotations

from uuid import UUID

from fastapi import WebSocket
import structlog

from backend.app.modules.execution.schemas.schemas import ExecutionEventDTO

logger = structlog.get_logger(__name__)


from starlette.websockets import WebSocketState


class ExecutionWSManager:
    """Manages active WebSocket connections for live execution engine updates."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """Accept a new WebSocket connection."""
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        if websocket not in self._connections:
            self._connections.append(websocket)
        logger.info("execution_ws_connected", client_count=len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove WebSocket connection."""
        if websocket in self._connections:
            self._connections.remove(websocket)
        logger.info("execution_ws_disconnected", client_count=len(self._connections))

    async def broadcast_event(
        self,
        execution_id: UUID,
        correlation_id: UUID,
        event: str,
        status: str,
        message: str,
    ) -> None:
        """Constructs and broadcasts an ExecutionEventDTO onto all active sockets."""
        dto = ExecutionEventDTO(
            execution_id=execution_id,
            correlation_id=correlation_id,
            event=event,
            status=status,
            message=message,
        )
        await self._send_json(dto.model_dump(mode="json"))

    # ------------------------------------------------------------------
    # Private Send
    # ------------------------------------------------------------------

    async def _send_json(self, payload: dict) -> None:
        if not self._connections:
            return
        disconnected: list[WebSocket] = []
        for socket in self._connections:
            try:
                await socket.send_json(payload)
            except Exception:
                disconnected.append(socket)

        for socket in disconnected:
            self.disconnect(socket)


execution_ws_manager = ExecutionWSManager()
