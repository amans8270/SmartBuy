"""Settings API router."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.api.dependencies import AdminUserDep, CurrentUserDep
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.settings.domain.entities import SettingsAudit

router = APIRouter(prefix="/settings", tags=["settings"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("", response_model=dict[str, dict[str, Any]])
async def get_all_settings(
    container: ContainerDep,
    _user: CurrentUserDep,
) -> dict[str, dict[str, Any]]:
    """Retrieve all settings grouped by category."""
    return await container.settings_service.get_all_settings_grouped()


@router.get("/audit", response_model=list[SettingsAudit])
async def get_settings_audit_logs(
    container: ContainerDep,
    _user: AdminUserDep,
) -> list[SettingsAudit]:
    """Retrieve the settings modification audit trail history."""
    return await container.settings_repository.get_audit_logs()


@router.get("/{category}", response_model=dict[str, Any])
async def get_category_settings(
    category: str,
    container: ContainerDep,
    _user: CurrentUserDep,
) -> dict[str, Any]:
    """Retrieve settings for a specific category."""
    cat_upper = category.upper()
    try:
        if cat_upper == "TRADING":
            settings = await container.settings_service.get_trading_settings()
        elif cat_upper == "RISK":
            settings = await container.settings_service.get_risk_settings()
        elif cat_upper == "AI":
            settings = await container.settings_service.get_ai_settings()
        else:
            raise ValueError(f"Unknown settings category: {category}")
        return settings.model_dump()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.put("/{category}", status_code=status.HTTP_204_NO_CONTENT)
async def update_category_settings(
    category: str,
    updates: dict[str, Any],
    container: ContainerDep,
    _user: AdminUserDep,
) -> None:
    """Partially update settings for a category (admin only)."""
    try:
        await container.settings_service.update_category(category, updates)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
