"""Notification repository for DB persistence."""

from uuid import UUID

from sqlalchemy import select, update, func

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import NotificationRecord
from backend.app.modules.notification.domain.entities import Notification
from backend.app.modules.notification.domain.enums import NotificationPriority, NotificationType


def _notification_from_record(rec: NotificationRecord) -> Notification:
    return Notification(
        notification_id=rec.notification_id,
        type=NotificationType(rec.type),
        title=rec.title,
        message=rec.message,
        priority=NotificationPriority(rec.priority),
        data=rec.data,
        is_read=rec.is_read,
        created_at=rec.created_at,
    )


class NotificationRepository:
    """Persistence boundary for human-readable notifications in PostgreSQL."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, notification: Notification) -> None:
        """Persist a new notification."""
        async with self._database_manager.session() as session:
            record = NotificationRecord(
                notification_id=notification.notification_id,
                type=notification.type,
                title=notification.title,
                message=notification.message,
                priority=notification.priority,
                data=notification.data,
                is_read=notification.is_read,
                created_at=notification.created_at,
            )
            session.add(record)
            await session.commit()

    async def get(self, notification_id: UUID) -> Notification | None:
        """Retrieve a specific notification by ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(NotificationRecord)
                .where(NotificationRecord.notification_id == notification_id)
                .limit(1)
            )
            rec = result.scalar_one_or_none()
            return _notification_from_record(rec) if rec else None

    async def get_unread_count(self) -> int:
        """Return count of unread notifications."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(func.count())
                .select_from(NotificationRecord)
                .where(NotificationRecord.is_read == False)
            )
            return int(result.scalar() or 0)

    async def get_all(self, limit: int = 50, offset: int = 0) -> list[Notification]:
        """Fetch paginated notifications sorted by created_at DESC."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(NotificationRecord)
                .order_by(NotificationRecord.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            return [_notification_from_record(r) for r in result.scalars().all()]

    async def mark_as_read(self, notification_id: UUID) -> None:
        """Mark a notification as read."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(NotificationRecord)
                .where(NotificationRecord.notification_id == notification_id)
                .values(is_read=True)
            )
            await session.commit()

    async def mark_all_as_read(self) -> None:
        """Mark all unread notifications as read."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(NotificationRecord)
                .where(NotificationRecord.is_read == False)
                .values(is_read=True)
            )
            await session.commit()
