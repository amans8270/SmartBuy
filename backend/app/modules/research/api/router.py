"""Research Department API router."""

from uuid import UUID
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from starlette.websockets import WebSocketState
from typing_extensions import Annotated
import structlog

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.research.domain.entities import ResearchReport, AgentStats

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/research", tags=["research"])
ContainerDep = Annotated[Container, Depends(get_container)]


# ── Connection Manager for WebSocket Broadcaster ───────────────────────────

class ResearchConnectionManager:
    """Manages active WebSocket connections for streaming live research session logs."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        if getattr(websocket, "client_state", None) != WebSocketState.CONNECTED:
            await websocket.accept()
        if websocket not in self.active_connections:
            self.active_connections.append(websocket)
        logger.info("research_ws_client_connected", count=len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("research_ws_client_disconnected", count=len(self.active_connections))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for conn in disconnected:
            self.disconnect(conn)


ws_manager = ResearchConnectionManager()


# ── REST API Endpoints ──────────────────────────────────────────────────────

@router.get("/report/{opportunity_id}", response_model=ResearchReport)
async def get_report(
    container: ContainerDep,
    opportunity_id: UUID,
) -> ResearchReport:
    """Retrieve the finalized multi-agent research report for a specific opportunity."""
    report = await container.research_repository.get_report(opportunity_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research report not found for opportunity: {opportunity_id}",
        )
    return report


@router.get("/agents/stats", response_model=Dict[str, AgentStats])
async def get_agents_stats(container: ContainerDep) -> Dict[str, AgentStats]:
    """Retrieve historical accuracy and precision stats for all specialized agents."""
    return await container.research_repository.get_agent_stats()


@router.get("/health", response_model=Dict[str, Any])
async def get_health(container: ContainerDep) -> Dict[str, Any]:
    """Retrieve research orchestrator and task scheduler health telemetry."""
    return container.ai_orchestrator.health.get_health_report()


# ── WebSocket Broadcast Endpoint ────────────────────────────────────────────

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
    """Live broadcast socket channel streaming real-time agent execution events and findings."""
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
        logger.warn("research_ws_endpoint_error", error=str(exc))
        ws_manager.disconnect(websocket)
