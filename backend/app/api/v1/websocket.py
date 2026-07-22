"""Central WebSocket router mapping connection paths to sub-module managers."""

from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from backend.app.modules.auth.services.token_service import TokenService
from backend.app.modules.market_data.websocket.market_ws import ws_manager as market_ws_manager
from backend.app.modules.position.websocket.position_ws import position_ws_manager
from backend.app.modules.mentor_ai.websocket.mentor_ws import ws_mentor
from backend.app.modules.replay.websocket.replay_ws import ws_replay

ws_router = APIRouter()


def verify_ws_token(websocket: WebSocket) -> bool:
    """Verify access JWT from query `token` or Authorization Bearer header."""
    token = websocket.query_params.get("token")
    if not token:
        auth = websocket.headers.get("authorization") or websocket.headers.get("Authorization")
        if auth and auth.lower().startswith("bearer "):
            token = auth.split(" ", 1)[1].strip()
    if not token:
        # Sec-WebSocket-Protocol: access_token,<jwt>
        proto = websocket.headers.get("sec-websocket-protocol") or ""
        parts = [p.strip() for p in proto.split(",") if p.strip()]
        if len(parts) >= 2 and parts[0].lower() in {"access_token", "bearer", "jwt"}:
            token = parts[1]
    if not token:
        return False
    try:
        token_service = TokenService()
        payload = token_service.decode_token(token)
        return payload.token_type == "access"
    except Exception:
        return False


@ws_router.websocket("/ws/market/{symbol}")
async def market_ws(websocket: WebSocket, symbol: str) -> None:
    """Stream live market ticks for a symbol."""
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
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
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    from backend.app.modules.position.websocket.ws_broadcaster import position_ws_broadcaster
    await position_ws_manager.connect(websocket)
    await position_ws_broadcaster.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        position_ws_manager.disconnect(websocket)
        await position_ws_broadcaster.disconnect(websocket)
    except Exception:
        position_ws_manager.disconnect(websocket)
        await position_ws_broadcaster.disconnect(websocket)


@ws_router.websocket("/ws/notifications")
async def notifications_ws(websocket: WebSocket) -> None:
    """Stream live in-app user notifications."""
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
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


@ws_router.websocket("/ws/approval")
async def approval_ws(websocket: WebSocket) -> None:
    """Stream live manual approval updates and countdowns."""
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    from backend.app.modules.approval.services.ws_broadcaster import approval_ws_manager
    await approval_ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        approval_ws_manager.disconnect(websocket)
    except Exception:
        approval_ws_manager.disconnect(websocket)


@ws_router.websocket("/ws/trade-review")
async def trade_review_ws(websocket: WebSocket) -> None:
    """Stream live trade review workspace updates and countdowns."""
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    from backend.app.modules.trade_review.services.ws_broadcaster import review_ws_manager
    await review_ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        review_ws_manager.disconnect(websocket)
    except Exception:
        review_ws_manager.disconnect(websocket)


@ws_router.websocket("/ws/execution")
async def execution_ws(websocket: WebSocket) -> None:
    """Stream live execution session and fill updates."""
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    from backend.app.modules.execution.services.ws_broadcaster import execution_ws_manager
    await execution_ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        execution_ws_manager.disconnect(websocket)
    except Exception:
        execution_ws_manager.disconnect(websocket)


@ws_router.websocket("/ws/mentor/{session_id}")
async def mentor_ws_route(websocket: WebSocket, session_id: str) -> None:
    """Stream live Mentor AI chat conversation."""
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await ws_mentor(websocket, UUID(session_id))


@ws_router.websocket("/ws/replay/{session_id}")
async def replay_ws_route(websocket: WebSocket, session_id: str) -> None:
    """Stream replay backtesting playback events."""
    if not verify_ws_token(websocket):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    container = websocket.app.state.container
    await ws_replay(websocket, UUID(session_id), container)
