"""WebSocket broadcaster for streaming active position updates to terminal connections."""

from __future__ import annotations

import asyncio
import json
from typing import Any, List
from starlette.websockets import WebSocket, WebSocketState
import structlog

from backend.app.modules.position.domain.entities import ActivePosition, PnLMetrics

logger = structlog.get_logger(__name__)


class PositionWebSocketBroadcaster:
    """Manages active WebSocket connections and broadcasts real-time P&L, stop-loss adjustments, and exits."""

    def __init__(self) -> None:
        self._active_connections: List[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        """Register a new client terminal connection."""
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        async with self._lock:
            if websocket not in self._active_connections:
                self._active_connections.append(websocket)
        logger.debug("pme_websocket_client_connected", count=len(self._active_connections))

    async def disconnect(self, websocket: WebSocket) -> None:
        """Deregister a disconnected client connection."""
        async with self._lock:
            if websocket in self._active_connections:
                self._active_connections.remove(websocket)
        logger.debug("pme_websocket_client_disconnected", count=len(self._active_connections))

    async def _broadcast(self, message: dict[str, Any]) -> None:
        """Send JSON payload to all active subscribers."""
        async with self._lock:
            disconnected = []
            for connection in self._active_connections:
                if connection.client_state == WebSocketState.DISCONNECTED:
                    disconnected.append(connection)
                    continue
                try:
                    await connection.send_json(message)
                except Exception as exc:
                    logger.debug("failed_sending_ws_json", error=str(exc))
                    disconnected.append(connection)

            for conn in disconnected:
                if conn in self._active_connections:
                    self._active_connections.remove(conn)

    async def broadcast_position(self, position: ActivePosition) -> None:
        """Broadcast a full position snapshot."""
        await self._broadcast({
            "event": "PositionUpdated",
            "position_id": str(position.position_id),
            "symbol": position.symbol,
            "status": position.status.value,
            "current_price": position.current_price,
            "current_stop_loss": position.current_stop_loss,
            "pnl": position.pnl,
        })

    async def broadcast_pnl(self, position: ActivePosition, pnl: PnLMetrics) -> None:
        """Broadcast unrealized/realized P&L tick updates."""
        await self._broadcast({
            "event": "PnLUpdated",
            "position_id": str(position.position_id),
            "unrealized_pnl": pnl.unrealized_pnl,
            "realized_pnl": pnl.realized_pnl,
            "pnl_percent": pnl.pnl_percent,
            "r_multiple": pnl.r_multiple,
            "drawdown": pnl.drawdown,
            "timestamp": pnl.timestamp.isoformat(),
        })

    async def broadcast_closed(self, position: ActivePosition) -> None:
        """Broadcast position final closure event."""
        await self._broadcast({
            "event": "PositionClosed",
            "position_id": str(position.position_id),
            "symbol": position.symbol,
            "exit_price": position.exit_price,
            "exit_time": position.exit_time.isoformat() if position.exit_time else None,
            "exit_reason": position.exit_reason,
            "pnl": position.pnl,
        })


position_ws_broadcaster = PositionWebSocketBroadcaster()
