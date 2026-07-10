"""Research API router."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.research.domain.entities import ResearchReport

router = APIRouter(prefix="/research", tags=["research"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/{correlation_id}", response_model=ResearchReport)
async def get_research_report(
    correlation_id: UUID,
    container: ContainerDep,
) -> ResearchReport:
    """Retrieve the latest research report associated with a correlation ID."""
    report = await container.research_repository.get(correlation_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research report not found for correlation ID: {correlation_id}",
        )
    return report
