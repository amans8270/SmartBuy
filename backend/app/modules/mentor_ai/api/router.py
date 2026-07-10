"""Mentor AI API router."""

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.mentor_ai.domain.entities import MentorContext, ChatSession

router = APIRouter(prefix="/mentor", tags=["mentor"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/context/today", response_model=MentorContext)
async def get_today_context(container: ContainerDep) -> MentorContext:
    """Retrieve today's MentorContext (cached in Redis)."""
    # 1. Try fetching from Redis cache
    context = await container.mentor_service.get_cached_context()
    if not context:
        # 2. Fallback to database
        from datetime import UTC, datetime
        today = datetime.now(UTC).date()
        context = await container.mentor_repository.get_context_for_date(today)

    if not context:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No mentor context found for today",
        )
    return context


@router.post("/sessions", response_model=ChatSession, status_code=status.HTTP_201_CREATED)
async def create_chat_session(container: ContainerDep) -> ChatSession:
    """Create a new chat session."""
    return await container.mentor_repository.create_chat_session()
