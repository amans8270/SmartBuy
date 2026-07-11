"""User repository — async SQLAlchemy CRUD for UserRecord."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import select, update

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import UserRecord

logger = structlog.get_logger(__name__)


class UserRepository:
    """Persistence boundary for user accounts."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def create(self, record: UserRecord) -> UserRecord:
        """Persist a new user record and return it."""
        async with self._database_manager.session() as session:
            session.add(record)
            await session.commit()
            await session.refresh(record)
            return record

    async def get_by_id(self, user_id: UUID) -> UserRecord | None:
        """Retrieve a user by primary key."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(UserRecord).where(UserRecord.id == user_id)
            )
            return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> UserRecord | None:
        """Retrieve a user by unique username."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(UserRecord).where(UserRecord.username == username)
            )
            return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> UserRecord | None:
        """Retrieve a user by unique email."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(UserRecord).where(UserRecord.email == email)
            )
            return result.scalar_one_or_none()

    async def update_last_login(self, user_id: UUID) -> None:
        """Stamp the last_login_at timestamp."""
        async with self._database_manager.session() as session:
            await session.execute(
                update(UserRecord)
                .where(UserRecord.id == user_id)
                .values(last_login_at=datetime.now(UTC))
            )
            await session.commit()
