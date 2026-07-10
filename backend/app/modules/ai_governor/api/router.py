"""AI Governor API router."""

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.ai_governor.domain.context import WorkflowContext

router = APIRouter(prefix="/ai", tags=["ai"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/workflow", response_model=WorkflowContext)
async def get_active_workflow(
    container: ContainerDep,
) -> WorkflowContext:
    """Retrieve the latest active trade signal workflow context."""
    workflow = container.governor_service.get_active_workflow()
    if workflow is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active AI workflow found",
        )
    return workflow
