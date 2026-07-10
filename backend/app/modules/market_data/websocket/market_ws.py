"""Market data WebSocket router."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
import structlog

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.market_data.domain.entities import Candle, OptionChainData, Tick

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/ws/market", tags=["market-ws"])
ContainerDep = Annotated[Container, Depends(get_container)]


class WebSocketManager:
    """Manages WebSocket connections and broadcasts streaming updates."""

    def __init__(self) -> None:
        # symbol.upper() -> list of WebSockets
        self._tick_connections: dict[str, list[WebSocket]] = {}
        # (symbol.upper(), timeframe.upper()) -> list of WebSockets
        self._candle_connections: dict[tuple[str, str], list[WebSocket]] = {}
        # symbol.upper() -> list of WebSockets
        self._option_connections: dict[str, list[WebSocket]] = {}

    async def connect_ticks(self, symbol: str, websocket: WebSocket) -> None:
        """Accept a tick stream connection."""
        await websocket.accept()
        self._tick_connections.setdefault(symbol.upper(), []).append(websocket)

    def disconnect_ticks(self, symbol: str, websocket: WebSocket) -> None:
        """Remove a tick stream connection."""
        sym = symbol.upper()
        if sym in self._tick_connections:
            if websocket in self._tick_connections[sym]:
                self._tick_connections[sym].remove(websocket)
            if not self._tick_connections[sym]:
                del self._tick_connections[sym]

    async def connect_candles(
        self, symbol: str, timeframe: str, websocket: WebSocket
    ) -> None:
        """Accept a candle stream connection."""
        await websocket.accept()
        key = (symbol.upper(), timeframe.upper())
        self._candle_connections.setdefault(key, []).append(websocket)

    def disconnect_candles(
        self, symbol: str, timeframe: str, websocket: WebSocket
    ) -> None:
        """Remove a candle stream connection."""
        key = (symbol.upper(), timeframe.upper())
        if key in self._candle_connections:
            if websocket in self._candle_connections[key]:
                self._candle_connections[key].remove(websocket)
            if not self._candle_connections[key]:
                del self._candle_connections[key]

    async def connect_options(self, symbol: str, websocket: WebSocket) -> None:
        """Accept an option chain connection."""
        await websocket.accept()
        self._option_connections.setdefault(symbol.upper(), []).append(websocket)

    def disconnect_options(self, symbol: str, websocket: WebSocket) -> None:
        """Remove an option chain connection."""
        sym = symbol.upper()
        if sym in self._option_connections:
            if websocket in self._option_connections[sym]:
                self._option_connections[sym].remove(websocket)
            if not self._option_connections[sym]:
                del self._option_connections[sym]

    async def broadcast_tick(self, tick: Tick) -> None:
        """Send tick update to all subscribed clients."""
        sym = tick.symbol.upper()
        connections = self._tick_connections.get(sym, [])
        if not connections:
            return
        payload = tick.model_dump(mode="json")
        await self._broadcast(connections, payload)

    async def broadcast_candle(self, candle: Candle) -> None:
        """Send candle update to all subscribed clients."""
        key = (candle.symbol.upper(), candle.timeframe.upper())
        connections = self._candle_connections.get(key, [])
        if not connections:
            return
        payload = candle.model_dump(mode="json")
        await self._broadcast(connections, payload)

    async def broadcast_option_chain(self, option_chain: OptionChainData) -> None:
        """Send option chain update to all subscribed clients."""
        sym = option_chain.symbol.upper()
        connections = self._option_connections.get(sym, [])
        if not connections:
            return
        payload = option_chain.model_dump(mode="json")
        await self._broadcast(connections, payload)

    async def _broadcast(self, connections: list[WebSocket], payload: dict) -> None:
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


@router.websocket("/{symbol}")
async def ws_market_ticks(
    websocket: WebSocket,
    symbol: str,
    container: ContainerDep,
) -> None:
    """Stream live ticks for a specific symbol."""
    await ws_manager.connect_ticks(symbol, websocket)
    # Ensure symbols are subscribed in the feed
    await container.market_data_service.subscribe_to_symbols([symbol])
    try:
        while True:
            # Keep connection alive / read any client messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_ticks(symbol, websocket)
    except Exception as exc:
        logger.error("ws_ticks_error", symbol=symbol, error=str(exc))
        ws_manager.disconnect_ticks(symbol, websocket)


@router.websocket("/candles/{symbol}/{timeframe}")
async def ws_market_candles(
    websocket: WebSocket,
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> None:
    """Stream live candles for a symbol and timeframe."""
    await ws_manager.connect_candles(symbol, timeframe, websocket)
    await container.market_data_service.subscribe_to_symbols([symbol])
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_candles(symbol, timeframe, websocket)
    except Exception as exc:
        logger.error(
            "ws_candles_error",
            symbol=symbol,
            timeframe=timeframe,
            error=str(exc),
        )
        ws_manager.disconnect_candles(symbol, timeframe, websocket)


@router.websocket("/option-chain/{symbol}")
async def ws_market_options(
    websocket: WebSocket,
    symbol: str,
    container: ContainerDep,
) -> None:
    """Stream option chain updates for a symbol."""
    await ws_manager.connect_options(symbol, websocket)
    await container.market_data_service.subscribe_to_symbols([symbol])
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_options(symbol, websocket)
    except Exception as exc:
        logger.error("ws_options_error", symbol=symbol, error=str(exc))
        ws_manager.disconnect_options(symbol, websocket)
