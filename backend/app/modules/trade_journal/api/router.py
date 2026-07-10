"""Trade journal API router."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.trade_journal.domain.entities import JournalEntry

router = APIRouter(prefix="/journal", tags=["journal"])
ContainerDep = Annotated[Container, Depends(get_container)]


class JournalUpdate(BaseModel):
    """Schema for updating a journal entry (user fields only)."""
    emotional_state: Optional[str] = None
    tags: Optional[list[str]] = None
    user_notes: Optional[str] = None


@router.get("/entries", response_model=list[JournalEntry])
async def get_entries(
    container: ContainerDep,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
) -> list[JournalEntry]:
    """Retrieve a paginated list of journal entries."""
    offset = (page - 1) * size
    return await container.journal_repository.list_paginated(limit=size, offset=offset)


@router.get("/entries/{entry_id}", response_model=JournalEntry)
async def get_entry(
    entry_id: UUID,
    container: ContainerDep,
) -> JournalEntry:
    """Retrieve a specific journal entry by ID."""
    entry = await container.journal_repository.get(entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Journal entry not found: {entry_id}",
        )
    return entry


@router.put("/entries/{entry_id}", response_model=JournalEntry)
async def update_entry(
    entry_id: UUID,
    updates: JournalUpdate,
    container: ContainerDep,
) -> JournalEntry:
    """Update user-modifiable fields (notes, emotional state, tags) of an entry."""
    try:
        # Filter out keys not sent (or use model_dump(exclude_unset=True))
        update_dict = updates.model_dump(exclude_unset=True)
        return await container.journal_service.update_entry(entry_id, update_dict)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get("/search", response_model=list[JournalEntry])
async def search_entries(
    q: str,
    container: ContainerDep,
) -> list[JournalEntry]:
    """Search journal entries by full-text matching."""
    return await container.journal_repository.search(q)
