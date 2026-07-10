"""Generic BrokerRepository for health, session, and sync log states."""

from datetime import UTC, datetime
from typing import Any, Optional
from uuid import UUID, uuid4
from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    BrokerHealthRecord,
    BrokerSessionRecord,
    BrokerSyncLogRecord,
)


class BrokerRepository:
    """Manages sessions, health audits, and synchronisation logs."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    # Sessions
    async def create_session(self, client_id: str, status: str = "ACTIVE") -> UUID:
        """Create a new session record."""
        session_id = uuid4()
        async with self._db_manager.session() as session:
            record = BrokerSessionRecord(
                session_id=session_id,
                client_id=client_id,
                status=status,
                active_at=datetime.now(UTC),
                created_at=datetime.now(UTC),
            )
            session.add(record)
            await session.commit()
        return session_id

    async def get_active_session(self, client_id: str) -> Optional[UUID]:
        """Fetch the most recent active session ID."""
        async with self._db_manager.session() as session:
            result = await session.execute(
                select(BrokerSessionRecord)
                .where(
                    BrokerSessionRecord.client_id == client_id,
                    BrokerSessionRecord.status == "ACTIVE",
                )
                .order_by(BrokerSessionRecord.created_at.desc())
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return record.session_id if record else None

    async def update_session_activity(self, session_id: UUID, status: str = "ACTIVE") -> None:
        """Touch the session timestamp."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerSessionRecord, session_id)
            if record:
                record.status = status
                record.active_at = datetime.now(UTC)
                await session.commit()

    # Health
    async def save_health(self, service_name: str, status: str, details: dict[str, Any]) -> None:
        """Log broker module health checks."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerHealthRecord, service_name)
            if record:
                record.status = status
                record.details = details
                record.checked_at = datetime.now(UTC)
            else:
                record = BrokerHealthRecord(
                    service_name=service_name,
                    status=status,
                    details=details,
                    checked_at=datetime.now(UTC),
                )
                session.add(record)
            await session.commit()

    async def get_health(self, service_name: str) -> Optional[dict[str, Any]]:
        """Fetch logged service health details."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerHealthRecord, service_name)
            if record:
                return {
                    "service_name": record.service_name,
                    "status": record.status,
                    "details": record.details,
                    "checked_at": record.checked_at,
                }
            return None

    # Sync Logs
    async def log_sync(
        self,
        entity_type: str,
        status: str,
        records_synced: int = 0,
        error_message: Optional[str] = None,
    ) -> UUID:
        """Create a sync process log entry."""
        sync_id = uuid4()
        async with self._db_manager.session() as session:
            record = BrokerSyncLogRecord(
                sync_id=sync_id,
                entity_type=entity_type,
                status=status,
                records_synced=records_synced,
                error_message=error_message,
                sync_time=datetime.now(UTC),
            )
            session.add(record)
            await session.commit()
        return sync_id
