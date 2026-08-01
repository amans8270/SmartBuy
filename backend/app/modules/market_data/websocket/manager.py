"""WebSocket connections manager."""

from typing import Any
from fastapi import WebSocket
import structlog
from backend.app.modules.market_data.domain.entities import Candle, OptionChain, Tick, MarketSnapshot
from backend.app.modules.market_data.domain.enums import MarketStatus

from starlette.websockets import WebSocketState

logger = structlog.get_logger(__name__)


class WebSocketManager:
    """Manages WebSocket connections and broadcasts streaming updates."""

    def __init__(self) -> None:
        # symbol.upper() -> list of WebSockets for Ticks
        self._tick_connections: dict[str, list[WebSocket]] = {}
        # (symbol.upper(), timeframe.upper()) -> list of WebSockets for Candles
        self._candle_connections: dict[tuple[str, str], list[WebSocket]] = {}
        # symbol.upper() -> list of WebSockets for Option Chains
        self._option_connections: dict[str, list[WebSocket]] = {}
        # symbol.upper() -> list of WebSockets for Snapshots
        self._snapshot_connections: dict[str, list[WebSocket]] = {}
        # list of WebSockets for general Market Status
        self._status_connections: list[WebSocket] = []

    async def connect_ticks(self, symbol: str, websocket: WebSocket) -> None:
        # getattr keeps this safe with plain/spec'd test doubles (real
        # starlette WebSockets always expose client_state).
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        sym = symbol.upper()
        if sym not in self._tick_connections:
            self._tick_connections[sym] = []
        if websocket not in self._tick_connections[sym]:
            self._tick_connections[sym].append(websocket)

    def disconnect_ticks(self, symbol: str, websocket: WebSocket) -> None:
        sym = symbol.upper()
        if sym in self._tick_connections:
            if websocket in self._tick_connections[sym]:
                self._tick_connections[sym].remove(websocket)
            if not self._tick_connections[sym]:
                del self._tick_connections[sym]

    async def connect_candles(self, symbol: str, timeframe: str, websocket: WebSocket) -> None:
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        key = (symbol.upper(), timeframe.upper())
        if key not in self._candle_connections:
            self._candle_connections[key] = []
        if websocket not in self._candle_connections[key]:
            self._candle_connections[key].append(websocket)

    def disconnect_candles(self, symbol: str, timeframe: str, websocket: WebSocket) -> None:
        key = (symbol.upper(), timeframe.upper())
        if key in self._candle_connections:
            if websocket in self._candle_connections[key]:
                self._candle_connections[key].remove(websocket)
            if not self._candle_connections[key]:
                del self._candle_connections[key]

    async def connect_options(self, symbol: str, websocket: WebSocket) -> None:
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        sym = symbol.upper()
        if sym not in self._option_connections:
            self._option_connections[sym] = []
        if websocket not in self._option_connections[sym]:
            self._option_connections[sym].append(websocket)

    def disconnect_options(self, symbol: str, websocket: WebSocket) -> None:
        sym = symbol.upper()
        if sym in self._option_connections:
            if websocket in self._option_connections[sym]:
                self._option_connections[sym].remove(websocket)
            if not self._option_connections[sym]:
                del self._option_connections[sym]

    async def connect_snapshots(self, symbol: str, websocket: WebSocket) -> None:
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        sym = symbol.upper()
        if sym not in self._snapshot_connections:
            self._snapshot_connections[sym] = []
        if websocket not in self._snapshot_connections[sym]:
            self._snapshot_connections[sym].append(websocket)

    def disconnect_snapshots(self, symbol: str, websocket: WebSocket) -> None:
        sym = symbol.upper()
        if sym in self._snapshot_connections:
            if websocket in self._snapshot_connections[sym]:
                self._snapshot_connections[sym].remove(websocket)
            if not self._snapshot_connections[sym]:
                del self._snapshot_connections[sym]

    async def connect_status(self, websocket: WebSocket) -> None:
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        if websocket not in self._status_connections:
            self._status_connections.append(websocket)

    def disconnect_status(self, websocket: WebSocket) -> None:
        if websocket in self._status_connections:
            self._status_connections.remove(websocket)

    async def broadcast_tick(self, tick: Tick) -> None:
        sym = tick.symbol.upper()
        connections = self._tick_connections.get(sym, [])
        if connections:
            payload = tick.model_dump(mode="json")
            await self._broadcast(connections, payload)

    async def broadcast_candle(self, candle: Candle) -> None:
        key = (candle.symbol.upper(), candle.timeframe.upper())
        connections = self._candle_connections.get(key, [])
        if connections:
            payload = candle.model_dump(mode="json")
            await self._broadcast(connections, payload)

    async def broadcast_option_chain(self, option_chain: OptionChain) -> None:
        sym = option_chain.symbol.upper()
        connections = self._option_connections.get(sym, [])
        if connections:
            payload = option_chain.model_dump(mode="json")
            await self._broadcast(connections, payload)

    async def broadcast_snapshot(self, snapshot: MarketSnapshot) -> None:
        sym = snapshot.symbol.upper()
        connections = self._snapshot_connections.get(sym, [])
        if connections:
            payload = snapshot.model_dump(mode="json")
            await self._broadcast(connections, payload)

    async def broadcast_market_status(self, status: MarketStatus) -> None:
        payload = {"status": status.value}
        await self._broadcast(self._status_connections, payload)

    async def _broadcast(self, connections: list[WebSocket], payload: Any) -> None:
        disconnected = []
        for ws in connections:
            try:
                await ws.send_json(payload)
            except Exception:
                disconnected.append(ws)

        for ws in disconnected:
            if ws in connections:
                connections.remove(ws)


# Global WebSocket Manager
ws_manager = WebSocketManager()
