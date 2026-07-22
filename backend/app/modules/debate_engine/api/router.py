"""Debate Engine API router."""

from uuid import UUID
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from typing_extensions import Annotated
import structlog

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.debate_engine.domain.entities import DebateReport

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/debate", tags=["debate"])
ContainerDep = Annotated[Container, Depends(get_container)]


# ── Connection Manager for WebSocket Broadcaster ───────────────────────────

class DebateConnectionManager:
    """Manages active WebSocket connections for streaming live debate sessions."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("debate_ws_client_connected", count=len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("debate_ws_client_disconnected", count=len(self.active_connections))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for conn in disconnected:
            self.disconnect(conn)


ws_manager = DebateConnectionManager()


# ── REST API Endpoints ──────────────────────────────────────────────────────

@router.get("/report/{opportunity_id}", response_model=DebateReport)
async def get_debate_report(
    container: ContainerDep,
    opportunity_id: UUID,
) -> DebateReport:
    """Retrieve the finalized debate report for a specific opportunity."""
    report = await container.debate_repository.get_debate_report(opportunity_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Debate report not found for opportunity: {opportunity_id}",
        )
    return report


@router.get("/health", response_model=Dict[str, Any])
async def get_health(container: ContainerDep) -> Dict[str, Any]:
    """Retrieve debate orchestrator and agents health diagnostics."""
    return container.debate_coordinator.health.get_health_report()


# ── WebSocket Broadcast Endpoint ────────────────────────────────────────────

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
    """Live broadcast socket channel streaming real-time debate agent completions."""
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
        logger.warn("debate_ws_endpoint_error", error=str(exc))
        ws_manager.disconnect(websocket)
