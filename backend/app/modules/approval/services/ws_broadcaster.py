"""WebSocket Broadcaster — broadcasts countdowns, new approvals, and status transitions."""

from __future__ import annotations

from uuid import UUID

from fastapi import WebSocket
import structlog

from backend.app.modules.approval.schemas.schemas import ApprovalEventDTO, CountdownDTO

logger = structlog.get_logger(__name__)


from starlette.websockets import WebSocketState


class ApprovalWSManager:
    """Manages active WebSocket connections for live approval status and countdown ticks."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """Accept a new connection."""
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        if websocket not in self._connections:
            self._connections.append(websocket)
        logger.info("approval_ws_connected", client_count=len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a connection."""
        if websocket in self._connections:
            self._connections.remove(websocket)
        logger.info("approval_ws_disconnected", client_count=len(self._connections))

    async def broadcast_countdown(
        self,
        approval_id: UUID,
        correlation_id: UUID,
        seconds_remaining: float,
        status: str,
    ) -> None:
        """Broadcast live seconds_remaining to all connected frontends."""
        dto = CountdownDTO(
            approval_id=approval_id,
            correlation_id=correlation_id,
            seconds_remaining=seconds_remaining,
            status=status,
        )
        await self._send_json(dto.model_dump(mode="json"))

    async def broadcast_event(self, dto: ApprovalEventDTO) -> None:
        """Broadcast status changes (new_approval, approved, rejected, expired)."""
        await self._send_json(dto.model_dump(mode="json"))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _send_json(self, payload: dict) -> None:
        if not self._connections:
            return
        disconnected: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_json(payload)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.disconnect(ws)


# Global singleton instance
approval_ws_manager = ApprovalWSManager()
