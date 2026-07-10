"""Central WebSocket router mapping connection paths to sub-module managers."""

from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.app.modules.market_data.websocket.market_ws import ws_manager as market_ws_manager
from backend.app.modules.position.websocket.position_ws import position_ws_manager
from backend.app.modules.mentor_ai.websocket.mentor_ws import ws_mentor
from backend.app.modules.replay.websocket.replay_ws import ws_replay

ws_router = APIRouter()


@ws_router.websocket("/ws/market/{symbol}")
async def market_ws(websocket: WebSocket, symbol: str) -> None:
    """Stream live market ticks for a symbol."""
    container = websocket.app.state.container
    await market_ws_manager.connect_ticks(symbol, websocket)
    await container.market_data_service.subscribe_to_symbols([symbol])
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        market_ws_manager.disconnect_ticks(symbol, websocket)
    except Exception:
        market_ws_manager.disconnect_ticks(symbol, websocket)


@ws_router.websocket("/ws/position")
async def position_ws(websocket: WebSocket) -> None:
    """Stream active position updates."""
    await position_ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        position_ws_manager.disconnect(websocket)
    except Exception:
        position_ws_manager.disconnect(websocket)


@ws_router.websocket("/ws/notifications")
async def notifications_ws(websocket: WebSocket) -> None:
    """Stream live in-app user notifications."""
    container = websocket.app.state.container
    ws_manager = container.notification_ws_manager
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect()
    except Exception:
        ws_manager.disconnect()


@ws_router.websocket("/ws/mentor/{session_id}")
async def mentor_ws_route(websocket: WebSocket, session_id: str) -> None:
    """Stream live Mentor AI chat conversation."""
    await ws_mentor(websocket, UUID(session_id))


@ws_router.websocket("/ws/replay/{session_id}")
async def replay_ws_route(websocket: WebSocket, session_id: str) -> None:
    """Stream replay backtesting playback events."""
    container = websocket.app.state.container
    await ws_replay(websocket, UUID(session_id), container)
