"""Notification API router."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.notification.api.schemas import UnreadCountResponse
from backend.app.modules.notification.domain.entities import Notification

router = APIRouter(prefix="/notifications", tags=["notifications"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("", response_model=list[Notification])
async def list_notifications(
    container: ContainerDep,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Notification]:
    """Retrieve a paginated list of notifications sorted by created_at DESC."""
    return await container.notification_service.get_all_notifications(limit=limit, offset=offset)


@router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_notification_count(container: ContainerDep) -> UnreadCountResponse:
    """Retrieve count of all unread notifications."""
    count = await container.notification_service.get_unread_count()
    return UnreadCountResponse(count=count)


@router.put("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_notification_as_read(
    notification_id: UUID,
    container: ContainerDep,
) -> None:
    """Mark a specific notification as read."""
    await container.notification_service.mark_as_read(notification_id)


@router.put("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_notifications_as_read(container: ContainerDep) -> None:
    """Bulk mark all unread notifications as read."""
    await container.notification_service.mark_all_as_read()
