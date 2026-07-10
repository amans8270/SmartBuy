"""Replay API router."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.replay.domain.entities import ReplaySession

router = APIRouter(prefix="/replay", tags=["replay"])
ContainerDep = Annotated[Container, Depends(get_container)]


class LoadReplayRequest(BaseModel):
    """Request schema to load a historical trade replay."""
    source_type: Literal["TRADE", "CORRELATION_ID", "TIME_RANGE"]
    source_id: str


class SessionStateResponse(BaseModel):
    """Response schema summarizing current session playback state."""
    session_id: UUID
    source_type: str
    source_id: str
    current_index: int
    total_events: int
    status: str
    speed: float


@router.post("/load", response_model=ReplaySession)
async def load_replay(
    req: LoadReplayRequest,
    container: ContainerDep,
) -> ReplaySession:
    """Load a trade replay session from event logs."""
    try:
        return await container.replay_service.load_replay(
            source_type=req.source_type,
            source_id=req.source_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get("/{session_id}", response_model=SessionStateResponse)
async def get_session_state(
    session_id: UUID,
    container: ContainerDep,
) -> SessionStateResponse:
    """Query current session details and playback index."""
    session = container.replay_service.get_session(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Replay session not found: {session_id}",
        )
    return SessionStateResponse(
        session_id=session.session_id,
        source_type=session.source_type,
        source_id=session.source_id,
        current_index=session.current_index,
        total_events=len(session.events),
        status=session.status,
        speed=session.speed,
    )
