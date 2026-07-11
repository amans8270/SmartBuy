"""Approval repository — persistence layer for approval sessions, history, and audit records."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID

import structlog
from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.approval.domain.entities import (
    ApprovalAuditRecord,
    ApprovalSession,
    ApprovalStatus,
    EvidenceSummary,
    RiskSummary,
    TradeCard,
)

logger = structlog.get_logger(__name__)


class ApprovalRepository:
    """Manages persistence of ApprovalSession, audit records, and history.

    All write methods are immutable-style: sessions are stored as serialized
    JSON blobs keyed by approval_id. The history table provides a full
    audit timeline per correlation_id.
    """

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._db = database_manager

    # ------------------------------------------------------------------
    # Session CRUD
    # ------------------------------------------------------------------

    async def save_session(self, session: ApprovalSession) -> None:
        """Persist or update an approval session."""
        async with self._db.session() as db:
            data = session.model_dump(mode="json")
            existing = await db.execute(
                text(
                    "SELECT approval_id FROM approval_sessions "
                    "WHERE approval_id = :aid"
                ),
                {"aid": str(session.approval_id)},
            )
            row = existing.fetchone()

            if row is None:
                await db.execute(
                    text(
                        "INSERT INTO approval_sessions "
                        "(approval_id, correlation_id, status, expires_in, expires_at, "
                        " created_at, updated_at, approved_at, rejected_at, expired_at, "
                        " archived_at, approved_by, rejected_by, rejection_reason, "
                        " trade_card_json, risk_summary_json, evidence_summary_json, "
                        " decision_id, risk_id, trader_ip) "
                        "VALUES "
                        "(:approval_id, :correlation_id, :status, :expires_in, :expires_at, "
                        " :created_at, :updated_at, :approved_at, :rejected_at, :expired_at, "
                        " :archived_at, :approved_by, :rejected_by, :rejection_reason, "
                        " :trade_card_json, :risk_summary_json, :evidence_summary_json, "
                        " :decision_id, :risk_id, :trader_ip)"
                    ),
                    _session_to_params(session),
                )
            else:
                await db.execute(
                    text(
                        "UPDATE approval_sessions SET "
                        "status = :status, updated_at = :updated_at, "
                        "approved_at = :approved_at, rejected_at = :rejected_at, "
                        "expired_at = :expired_at, archived_at = :archived_at, "
                        "approved_by = :approved_by, rejected_by = :rejected_by, "
                        "rejection_reason = :rejection_reason, "
                        "trade_card_json = :trade_card_json, "
                        "risk_summary_json = :risk_summary_json, "
                        "evidence_summary_json = :evidence_summary_json, "
                        "trader_ip = :trader_ip "
                        "WHERE approval_id = :approval_id"
                    ),
                    _session_to_params(session),
                )
            await db.commit()

    async def get_session(self, approval_id: UUID) -> ApprovalSession | None:
        """Retrieve a session by its approval_id."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM approval_sessions WHERE approval_id = :aid"
                ),
                {"aid": str(approval_id)},
            )
            row = result.mappings().fetchone()
            if row is None:
                return None
            return _row_to_session(dict(row))

    async def get_session_by_correlation(self, correlation_id: UUID) -> ApprovalSession | None:
        """Retrieve the most recent session for a correlation ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM approval_sessions "
                    "WHERE correlation_id = :cid "
                    "ORDER BY created_at DESC LIMIT 1"
                ),
                {"cid": str(correlation_id)},
            )
            row = result.mappings().fetchone()
            if row is None:
                return None
            return _row_to_session(dict(row))

    async def get_pending_session(self) -> ApprovalSession | None:
        """Return the single active pending session (if any)."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM approval_sessions "
                    "WHERE status = 'PENDING' "
                    "ORDER BY created_at DESC LIMIT 1"
                ),
            )
            row = result.mappings().fetchone()
            if row is None:
                return None
            return _row_to_session(dict(row))

    async def list_history(self, limit: int = 50, offset: int = 0) -> list[ApprovalSession]:
        """Return approval session history, newest first."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM approval_sessions "
                    "ORDER BY created_at DESC "
                    "LIMIT :limit OFFSET :offset"
                ),
                {"limit": limit, "offset": offset},
            )
            rows = result.mappings().fetchall()
            return [_row_to_session(dict(r)) for r in rows]

    # ------------------------------------------------------------------
    # Audit
    # ------------------------------------------------------------------

    async def save_audit(self, record: ApprovalAuditRecord) -> None:
        """Append an immutable audit record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO approval_audit "
                    "(audit_id, approval_id, correlation_id, action, actor_id, "
                    " trader_ip, reason, decision_id, risk_id, duration_ms, "
                    " recorded_at, metadata_json) "
                    "VALUES "
                    "(:audit_id, :approval_id, :correlation_id, :action, :actor_id, "
                    " :trader_ip, :reason, :decision_id, :risk_id, :duration_ms, "
                    " :recorded_at, :metadata_json)"
                ),
                {
                    "audit_id": str(record.audit_id),
                    "approval_id": str(record.approval_id),
                    "correlation_id": str(record.correlation_id),
                    "action": record.action,
                    "actor_id": str(record.actor_id) if record.actor_id else None,
                    "trader_ip": record.trader_ip,
                    "reason": record.reason,
                    "decision_id": str(record.decision_id) if record.decision_id else None,
                    "risk_id": str(record.risk_id) if record.risk_id else None,
                    "duration_ms": record.duration_ms,
                    "recorded_at": record.recorded_at.isoformat(),
                    "metadata_json": json.dumps(record.metadata),
                },
            )
            await db.commit()

    async def get_audit_trail(self, approval_id: UUID) -> list[ApprovalAuditRecord]:
        """Return the complete audit trail for an approval session."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM approval_audit "
                    "WHERE approval_id = :aid "
                    "ORDER BY recorded_at ASC"
                ),
                {"aid": str(approval_id)},
            )
            rows = result.mappings().fetchall()
            return [_row_to_audit(dict(r)) for r in rows]


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _session_to_params(session: ApprovalSession) -> dict:
    return {
        "approval_id": str(session.approval_id),
        "correlation_id": str(session.correlation_id),
        "status": session.status,
        "expires_in": session.expires_in,
        "expires_at": session.expires_at.isoformat() if session.expires_at else None,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "approved_at": session.approved_at.isoformat() if session.approved_at else None,
        "rejected_at": session.rejected_at.isoformat() if session.rejected_at else None,
        "expired_at": session.expired_at.isoformat() if session.expired_at else None,
        "archived_at": session.archived_at.isoformat() if session.archived_at else None,
        "approved_by": str(session.approved_by) if session.approved_by else None,
        "rejected_by": str(session.rejected_by) if session.rejected_by else None,
        "rejection_reason": session.rejection_reason,
        "trade_card_json": session.trade_card.model_dump_json() if session.trade_card else None,
        "risk_summary_json": (
            session.risk_summary.model_dump_json() if session.risk_summary else None
        ),
        "evidence_summary_json": (
            session.evidence_summary.model_dump_json() if session.evidence_summary else None
        ),
        "decision_id": str(session.decision_id) if session.decision_id else None,
        "risk_id": str(session.risk_id) if session.risk_id else None,
        "trader_ip": session.trader_ip,
    }


def _row_to_session(row: dict) -> ApprovalSession:
    trade_card = None
    if row.get("trade_card_json"):
        trade_card = TradeCard.model_validate_json(row["trade_card_json"])

    risk_summary = None
    if row.get("risk_summary_json"):
        risk_summary = RiskSummary.model_validate_json(row["risk_summary_json"])

    evidence_summary = None
    if row.get("evidence_summary_json"):
        evidence_summary = EvidenceSummary.model_validate_json(row["evidence_summary_json"])

    def _dt(val: str | None) -> datetime | None:
        if not val:
            return None
        if isinstance(val, datetime):
            return val.replace(tzinfo=UTC) if val.tzinfo is None else val
        return datetime.fromisoformat(val).replace(tzinfo=UTC)

    def _uuid(val: str | None) -> UUID | None:
        return UUID(val) if val else None

    return ApprovalSession(
        approval_id=UUID(str(row["approval_id"])),
        correlation_id=UUID(str(row["correlation_id"])),
        status=row["status"],
        expires_in=int(row["expires_in"]),
        created_at=_dt(row.get("created_at")) or datetime.now(UTC),
        updated_at=_dt(row.get("updated_at")) or datetime.now(UTC),
        expires_at=_dt(row.get("expires_at")),
        approved_at=_dt(row.get("approved_at")),
        rejected_at=_dt(row.get("rejected_at")),
        expired_at=_dt(row.get("expired_at")),
        archived_at=_dt(row.get("archived_at")),
        approved_by=_uuid(row.get("approved_by")),
        rejected_by=_uuid(row.get("rejected_by")),
        rejection_reason=row.get("rejection_reason"),
        trade_card=trade_card,
        risk_summary=risk_summary,
        evidence_summary=evidence_summary,
        decision_id=_uuid(row.get("decision_id")),
        risk_id=_uuid(row.get("risk_id")),
        trader_ip=row.get("trader_ip"),
    )


def _row_to_audit(row: dict) -> ApprovalAuditRecord:
    metadata: dict = {}
    if row.get("metadata_json"):
        try:
            metadata = json.loads(row["metadata_json"])
        except Exception:
            metadata = {}

    def _dt(val: str | None) -> datetime | None:
        if not val:
            return None
        if isinstance(val, datetime):
            return val.replace(tzinfo=UTC) if val.tzinfo is None else val
        return datetime.fromisoformat(val).replace(tzinfo=UTC)

    return ApprovalAuditRecord(
        audit_id=UUID(str(row["audit_id"])),
        approval_id=UUID(str(row["approval_id"])),
        correlation_id=UUID(str(row["correlation_id"])),
        action=row["action"],
        actor_id=UUID(str(row["actor_id"])) if row.get("actor_id") else None,
        trader_ip=row.get("trader_ip"),
        reason=row.get("reason"),
        decision_id=UUID(str(row["decision_id"])) if row.get("decision_id") else None,
        risk_id=UUID(str(row["risk_id"])) if row.get("risk_id") else None,
        duration_ms=float(row["duration_ms"]) if row.get("duration_ms") else None,
        recorded_at=_dt(row.get("recorded_at")) or datetime.now(UTC),
        metadata=metadata,
    )
