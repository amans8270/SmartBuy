"""Audit logger for tracking Execution Engine operations and payload states."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

import structlog
from sqlalchemy import text

from backend.app.core.database.manager import DatabaseManager

logger = structlog.get_logger(__name__)


class OrderAuditService:
    """Records immutable compliance audit records for execution operations."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._db = database_manager

    async def record_audit(
        self,
        *,
        execution_id: UUID,
        correlation_id: UUID,
        action: str,
        payload: dict[str, Any],
        user_id: Optional[UUID] = None,
        old_state: Optional[dict[str, Any]] = None,
        new_state: Optional[dict[str, Any]] = None,
    ) -> None:
        """Saves an immutable audit trail entry in the database."""
        async with self._db.session() as db:
            audit_id = uuid4()
            now = datetime.now(UTC)

            # Dump dictionaries to JSON strings or dict depending on DB type
            # We serialize to string for maximum database dialect safety in raw SQL
            meta_json = json.dumps(payload)
            old_json = json.dumps(old_state) if old_state else None
            new_json = json.dumps(new_state) if new_state else None

            await db.execute(
                text(
                    "INSERT INTO audit_logs ("
                    "   audit_id, timestamp, action, module, entity_type, entity_id, user_id, "
                    "   correlation_id, request_id, old_state, new_state, metadata"
                    ") VALUES ("
                    "   :aid, :timestamp, :action, :module, :etype, :eid, :uid, "
                    "   :cid, :req_id, :old, :new, :meta"
                    ")"
                ),
                {
                    "aid": str(audit_id),
                    "timestamp": now,
                    "action": action,
                    "module": "execution",
                    "etype": "execution",
                    "eid": str(execution_id),
                    "uid": str(user_id) if user_id else None,
                    "cid": str(correlation_id),
                    "req_id": str(correlation_id),
                    # Since sqlite doesn't support json directly in raw sql string inserts easily without cast,
                    # we insert null or let the type decorator handle it. We can insert null or cast to JSON if pg.
                    # Or simpler: insert metadata as a text string or let db serialize it.
                    # Actually, raw SQL insertion of JSON values requires mapping.
                    # Let's map it safely by passing dictionaries to parameters so sqlalchemy dialect maps it correctly!
                    "old": old_state,
                    "new": new_state,
                    "meta": payload,
                },
            )
            await db.commit()
            logger.info("execution_audit_recorded", execution_id=str(execution_id), action=action)
