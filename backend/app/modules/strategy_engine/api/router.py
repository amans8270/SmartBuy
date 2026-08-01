"""Strategy Engine API router."""

from datetime import datetime
from uuid import UUID
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from starlette.websockets import WebSocketState
from typing_extensions import Annotated
import structlog

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.strategy_engine.api.schemas import (
    StrategyCreate,
    StrategyResponse,
    StrategyUpdate,
)
from backend.app.modules.strategy_engine.domain.entities import Strategy, StrategyRanking
from backend.app.modules.strategy_engine.domain.enums import StrategyStatus

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/strategies", tags=["strategies"])
ContainerDep = Annotated[Container, Depends(get_container)]


# ── Connection Manager for WebSocket Broadcaster ───────────────────────────

class StrategyConnectionManager:
    """Manages active WebSocket connections for strategy evaluation streaming."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        if websocket not in self.active_connections:
            self.active_connections.append(websocket)
        logger.info("strategy_ws_client_connected", count=len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("strategy_ws_client_disconnected", count=len(self.active_connections))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for conn in disconnected:
            self.disconnect(conn)


ws_manager = StrategyConnectionManager()


# ── Legacy Endpoints (Backward Compatible) ──────────────────────────────────

@router.get("", response_model=list[StrategyResponse])
async def list_all_strategies(container: ContainerDep) -> list[Strategy]:
    """Retrieve all available strategies."""
    return await container.strategy_engine.get_strategies()


@router.post("", response_model=StrategyResponse, status_code=status.HTTP_201_CREATED)
async def create_strategy(
    payload: StrategyCreate,
    container: ContainerDep,
) -> Strategy:
    """Create a new custom strategy with validated rule conditions."""
    strategy = Strategy(
        name=payload.name,
        description=payload.description,
        entry_conditions=payload.entry_conditions,
        priority=payload.priority,
        status=StrategyStatus.ENABLED,
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )
    await container.strategy_engine.add_strategy(strategy)
    return strategy


@router.put("/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(
    strategy_id: UUID,
    payload: StrategyUpdate,
    container: ContainerDep,
) -> Strategy:
    """Update configurations of an existing strategy."""
    strategy = container.strategy_coordinator.registry.get(strategy_id)
    if not strategy:
        strategy = await container.strategy_repository.get(strategy_id)

    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Strategy not found: {strategy_id}",
        )

    # Perform updates
    update_data = payload.model_dump(exclude_unset=True)
    merged_data = strategy.model_dump()
    merged_data.update(update_data)
    
    updated_strategy = Strategy(**merged_data)
    await container.strategy_engine.update_strategy(updated_strategy)
    return updated_strategy


@router.delete("/{strategy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disable_strategy(
    strategy_id: UUID,
    container: ContainerDep,
) -> None:
    """Soft-delete/disable a strategy by strategy ID."""
    strategy = container.strategy_coordinator.registry.get(strategy_id)
    if not strategy:
        strategy = await container.strategy_repository.get(strategy_id)

    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Strategy not found: {strategy_id}",
        )

    await container.strategy_engine.disable_strategy(strategy_id)


@router.get("/signals", response_model=list[dict])
async def get_signals_history(
    container: ContainerDep,
    start: datetime = Query(alias="from"),
    end: datetime = Query(alias="to"),
) -> list[dict]:
    """Retrieve historical logs of triggered strategy signals."""
    return await container.strategy_engine.get_signals(start, end)


# ── Advanced Strategy Intelligence Endpoints ────────────────────────────────

@router.get("/current-strategies", response_model=List[str])
async def current_strategies(
    container: ContainerDep,
    symbol: str = "NIFTY",
    timeframe: str = "1M",
) -> List[str]:
    """Get active and eligible strategy list for the current market state."""
    return await container.strategy_engine._cache.get_eligible_strategies(symbol, timeframe)


@router.get("/strategy-rankings", response_model=List[Dict[str, Any]])
async def strategy_rankings(
    container: ContainerDep,
    symbol: str = "NIFTY",
    timeframe: str = "1M",
) -> List[Dict[str, Any]]:
    """Retrieve the latest scored and sorted strategy ranking list."""
    rankings = await container.strategy_engine._cache.get_rankings(symbol, timeframe)
    return [r.model_dump() for r in rankings]


@router.get("/strategy-history", response_model=List[Dict[str, Any]])
async def strategy_history(
    container: ContainerDep,
    strategy_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
) -> List[Dict[str, Any]]:
    """Get historical eligibility check records for a strategy."""
    records = await container.strategy_repository.get_evaluations_history(strategy_id, limit)
    return [
        {
            "evaluation_id": str(r.evaluation_id),
            "strategy_id": str(r.strategy_id),
            "strategy_name": r.strategy_name,
            "eligible": r.eligible,
            "score": r.score,
            "reasons": r.reasons,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
        }
        for r in records
    ]


@router.get("/strategy-registry", response_model=List[StrategyResponse])
async def strategy_registry(container: ContainerDep) -> List[Strategy]:
    """List all registered strategy definitions currently available."""
    return container.strategy_coordinator.registry.get_all()


@router.get("/strategy-configurations", response_model=List[Dict[str, Any]])
async def strategy_configurations(container: ContainerDep) -> List[Dict[str, Any]]:
    """Get configurations details for all active strategies."""
    strategies = container.strategy_coordinator.registry.get_all()
    return [
        {
            "strategy_id": str(s.strategy_id),
            "name": s.name,
            "version": s.version,
            "status": s.status.value,
            "allowed_sessions": [session.value for session in s.allowed_sessions],
            "min_market_quality": s.min_market_quality,
            "min_confidence": s.min_confidence,
            "min_liquidity": s.min_liquidity,
            "min_trend_strength": s.min_trend_strength,
            "risk_profile": s.risk_profile,
            "priority": s.priority,
        }
        for s in strategies
    ]


@router.get("/health", response_model=Dict[str, Any])
async def get_health(container: ContainerDep) -> Dict[str, Any]:
    """Retrieve strategy engine health report."""
    return container.strategy_coordinator.health.get_health_report()


# ── WebSocket Broadcast Endpoint ────────────────────────────────────────────

@router.websocket("/ws/{symbol}")
async def websocket_endpoint(websocket: WebSocket, symbol: str) -> None:
    """Live broadcast socket channel streaming eligible strategies, scores, and rankings."""
    from fastapi import status as ws_status
    from backend.app.api.v1.websocket import verify_ws_token

    if not verify_ws_token(websocket):
        await websocket.close(code=ws_status.WS_1008_POLICY_VIOLATION)
        return
    await ws_manager.connect(websocket)
    try:
        while True:
            # We keep the connection alive. Actual broadcasts are triggered via ws_manager.broadcast()
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as exc:
        logger.warn("strategy_ws_endpoint_error", error=str(exc))
        ws_manager.disconnect(websocket)
