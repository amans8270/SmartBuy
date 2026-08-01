"""Paper trading API router."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.paper_trading.domain.entities import PaperAccount

router = APIRouter(prefix="/paper-trading", tags=["paper-trading"])
ContainerDep = Annotated[Container, Depends(get_container)]


class ResetRequest(BaseModel):
    """Request schema for resetting paper account."""
    initial_balance: float = 100000.0


class UpdateCapitalRequest(BaseModel):
    """Request schema for modifying paper account virtual balance."""
    new_balance: float


@router.get("/account", response_model=PaperAccount)
async def get_paper_account(container: ContainerDep) -> PaperAccount:
    """Retrieve the current paper account state."""
    return await container.paper_account_manager.get_account()


@router.post("/reset", response_model=PaperAccount)
async def reset_paper_account(
    req: ResetRequest,
    container: ContainerDep,
) -> PaperAccount:
    """Reset the paper trading account state."""
    return await container.paper_account_manager.reset_account(
        initial_balance=req.initial_balance
    )


@router.post("/capital", response_model=PaperAccount)
async def update_paper_capital(
    req: UpdateCapitalRequest,
    container: ContainerDep,
) -> PaperAccount:
    """Modify user paper account capital without clearing trade history logs."""
    if req.new_balance < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Paper capital balance must be non-negative.",
        )
    return await container.paper_account_manager.update_capital(
        new_balance=req.new_balance
    )


@router.get("/history", response_model=list[dict])
async def get_paper_history(container: ContainerDep) -> list[dict]:
    """Retrieve a log of all simulated paper trade fills."""
    return await container.paper_repository.get_trades()
