"""Market data WebSocket router."""

import asyncio
from typing import Annotated, Any
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
import structlog
from backend.app.core.dependency_injection.container import get_container
from backend.app.modules.market_data.websocket.manager import ws_manager, WebSocketManager

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/ws/market", tags=["market-ws"])
ContainerDep = Annotated[Any, Depends(get_container)]


@router.websocket("/ticks/{symbol}")
async def ws_market_ticks(
    websocket: WebSocket,
    symbol: str,
    container: ContainerDep,
) -> None:
    """Stream live ticks for a specific symbol."""
    await ws_manager.connect_ticks(symbol, websocket)
    await container.market_data_service.subscribe_to_symbols([symbol])
    try:
        while True:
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
        logger.error("ws_candles_error", symbol=symbol, timeframe=timeframe, error=str(exc))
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


@router.websocket("/snapshot/{symbol}")
async def ws_market_snapshots(
    websocket: WebSocket,
    symbol: str,
    container: ContainerDep,
) -> None:
    """Stream unified snapshot updates for a symbol."""
    await ws_manager.connect_snapshots(symbol, websocket)
    await container.market_data_service.subscribe_to_symbols([symbol])
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_snapshots(symbol, websocket)
    except Exception as exc:
        logger.error("ws_snapshots_error", symbol=symbol, error=str(exc))
        ws_manager.disconnect_snapshots(symbol, websocket)


@router.websocket("/status")
async def ws_market_status(
    websocket: WebSocket,
) -> None:
    """Stream market status state changes."""
    await ws_manager.connect_status(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_status(websocket)
    except Exception as exc:
        logger.error("ws_status_error", error=str(exc))
        ws_manager.disconnect_status(websocket)
