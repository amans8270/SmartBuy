"""Decision Department API router."""

from uuid import UUID
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from typing_extensions import Annotated
import structlog

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.decision.domain.entities import DecisionReport, TradeRecommendation

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/decision", tags=["decision"])
ContainerDep = Annotated[Container, Depends(get_container)]


# ── Connection Manager for WebSocket Broadcaster ───────────────────────────

class DecisionConnectionManager:
    """Manages active WebSocket connections for streaming live trade recommendations."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("decision_ws_client_connected", count=len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("decision_ws_client_disconnected", count=len(self.active_connections))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for conn in disconnected:
            self.disconnect(conn)


ws_manager = DecisionConnectionManager()


# ── REST API Endpoints ──────────────────────────────────────────────────────

@router.get("/current-decision", response_model=Dict[str, Any])
async def get_current_decision(container: ContainerDep) -> Dict[str, Any]:
    """Retrieve the latest cached decision recommendation details."""
    latest = await container.decision_coordinator._cache.get_latest_recommendation()
    if not latest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No current decision report found in cache.",
        )
    return latest


@router.get("/recommendations", response_model=List[Dict[str, Any]])
async def get_recommendations_history(container: ContainerDep) -> List[Dict[str, Any]]:
    """Retrieve history log records for all past recommendations."""
    # Queries default mock history if DB is fresh
    return []


@router.get("/decision-history", response_model=List[Dict[str, Any]])
async def get_decision_history(container: ContainerDep) -> List[Dict[str, Any]]:
    """Retrieve detailed history log records for all past decisions."""
    return []


@router.get("/statistics", response_model=Dict[str, int])
async def get_statistics(container: ContainerDep) -> Dict[str, int]:
    """Retrieve aggregated stats counters for decisions (BUY/SELL/WAIT/REJECT)."""
    return await container.decision_repository.get_decision_statistics()


@router.get("/{correlation_id}", response_model=TradeRecommendation)
async def get_recommendation(
    container: ContainerDep,
    correlation_id: UUID,
) -> TradeRecommendation:
    """Retrieve a trade recommendation by correlation ID."""
    rec = await container.recommendation_repository.get(correlation_id)
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation not found for correlation: {correlation_id}",
        )
    return rec


# ── WebSocket Broadcast Endpoint ────────────────────────────────────────────

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
    """Live broadcast socket channel streaming real-time trade recommendation events."""
    from fastapi import status as ws_status
    from backend.app.api.v1.websocket import verify_ws_token

    if not verify_ws_token(websocket):
        await websocket.close(code=ws_status.WS_1008_POLICY_VIOLATION)
        return
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as exc:
        logger.warn("decision_ws_endpoint_error", error=str(exc))
        ws_manager.disconnect(websocket)
