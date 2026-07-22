"""Trade Opportunity Engine API router."""

from datetime import datetime
from uuid import UUID
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from typing_extensions import Annotated
import structlog

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.trade_opportunity.domain.entities import TradeOpportunity

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/opportunities", tags=["opportunities"])
ContainerDep = Annotated[Container, Depends(get_container)]


# ── Connection Manager for WebSocket Broadcaster ───────────────────────────

class OpportunityConnectionManager:
    """Manages active WebSocket connections for streaming live trade opportunities."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("opportunity_ws_client_connected", count=len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("opportunity_ws_client_disconnected", count=len(self.active_connections))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for conn in disconnected:
            self.disconnect(conn)


ws_manager = OpportunityConnectionManager()


# ── REST API Endpoints ──────────────────────────────────────────────────────

@router.get("/current-opportunities", response_model=List[TradeOpportunity])
async def get_current_opportunities(
    container: ContainerDep,
    instrument: Optional[str] = None,
) -> List[TradeOpportunity]:
    """Retrieve all active candidate trade opportunities."""
    if instrument:
        return await container.opportunity_coordinator._cache.get_opportunities(instrument)
    return await container.opportunity_repository.list_active()


@router.get("/opportunity-history", response_model=List[Dict[str, Any]])
async def get_opportunity_history(
    container: ContainerDep,
    limit: int = Query(default=50, ge=1, le=100),
) -> List[Dict[str, Any]]:
    """Retrieve historical log of all detected trade opportunities."""
    return await container.opportunity_repository.get_history(limit)


@router.get("/high-priority", response_model=List[TradeOpportunity])
async def get_high_priority(container: ContainerDep) -> List[TradeOpportunity]:
    """Retrieve all high-priority (Priority 1) candidate opportunities."""
    active = await container.opportunity_repository.list_active()
    return [opp for opp in active if opp.priority == 1]


@router.get("/opportunity-details", response_model=TradeOpportunity)
async def get_opportunity_details(
    container: ContainerDep,
    opportunity_id: UUID,
) -> TradeOpportunity:
    """Retrieve detailed state attributes for a specific opportunity."""
    opp = await container.opportunity_repository.get(opportunity_id)
    if not opp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Opportunity not found: {opportunity_id}",
        )
    return opp


@router.get("/health", response_model=Dict[str, Any])
async def get_health(container: ContainerDep) -> Dict[str, Any]:
    """Retrieve Opportunity Engine health metrics."""
    return container.opportunity_coordinator.health.get_health_report()


# ── WebSocket Broadcast Endpoint ────────────────────────────────────────────

@router.websocket("/ws/{instrument}")
async def websocket_endpoint(websocket: WebSocket, instrument: str) -> None:
    """Live broadcast socket channel streaming new trade opportunities and priority updates."""
    from fastapi import status as ws_status
    from backend.app.api.v1.websocket import verify_ws_token

    if not verify_ws_token(websocket):
        await websocket.close(code=ws_status.WS_1008_POLICY_VIOLATION)
        return
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep the socket alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as exc:
        logger.warn("opportunity_ws_endpoint_error", error=str(exc))
        ws_manager.disconnect(websocket)
