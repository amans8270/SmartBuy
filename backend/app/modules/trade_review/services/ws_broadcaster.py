"""WebSocket broadcaster streaming trade review workspace updates and countdowns."""

from __future__ import annotations

from uuid import UUID

from fastapi import WebSocket
import structlog

from backend.app.modules.trade_review.schemas.schemas import ReviewEventDTO, CountdownDTO, ReviewWorkspaceDTO

logger = structlog.get_logger(__name__)


class ReviewWSManager:
    """Manages connected client WebSocket sessions for live trade review updates."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """Accept new WebSocket connection."""
        await websocket.accept()
        self._connections.append(websocket)
        logger.info("review_ws_connected", client_count=len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove WebSocket connection."""
        if websocket in self._connections:
            self._connections.remove(websocket)
        logger.info("review_ws_disconnected", client_count=len(self._connections))

    async def broadcast_countdown(
        self,
        review_id: UUID,
        correlation_id: UUID,
        seconds_remaining: float,
        status: str,
    ) -> None:
        """Broadcast live countdown seconds to all active frontends."""
        dto = CountdownDTO(
            review_id=review_id,
            correlation_id=correlation_id,
            seconds_remaining=seconds_remaining,
            status=status,
        )
        await self._send_json(dto.model_dump(mode="json"))

    async def broadcast_event(self, dto: ReviewEventDTO) -> None:
        """Broadcast workspace created, updated, or trader action events."""
        await self._send_json(dto.model_dump(mode="json"))

    # ------------------------------------------------------------------
    # Private Send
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
review_ws_manager = ReviewWSManager()
