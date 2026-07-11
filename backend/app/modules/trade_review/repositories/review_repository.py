"""Persistence repository for the Trade Review Workspace & Approval Center."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID

import structlog
from sqlalchemy import text

from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.trade_review.domain.entities import (
    CaseSection,
    EvidenceGraphSection,
    EvidenceItem,
    HistoricalSimilarTradesSection,
    MarketOverviewSection,
    ReviewActionRecord,
    ReviewAuditRecord,
    ReviewSession,
    ReviewStatus,
    ReviewWorkspace,
    RiskCaseSection,
    AIResearchSummarySection,
    TimelineEvent,
    TradeRecommendationSection,
    TradeTimelineSection,
    TraderNotesSection,
)

logger = structlog.get_logger(__name__)


class ReviewRepository:
    """Manages database persistence of ReviewSession, review actions, and audit logs."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._db = database_manager

    # ------------------------------------------------------------------
    # Session Persistence
    # ------------------------------------------------------------------

    async def save_session(self, session: ReviewSession) -> None:
        """Create or update a review session record."""
        async with self._db.session() as db:
            existing = await db.execute(
                text(
                    "SELECT review_id FROM review_sessions "
                    "WHERE review_id = :rid"
                ),
                {"rid": str(session.review_id)},
            )
            row = existing.fetchone()

            params = _session_to_params(session)

            if row is None:
                await db.execute(
                    text(
                        "INSERT INTO review_sessions "
                        "(review_id, correlation_id, status, expires_in, expires_at, "
                        " created_at, actioned_at, archived_at, actioned_by, "
                        " rejection_reason, decision_id, risk_id, trader_ip) "
                        "VALUES "
                        "(:review_id, :correlation_id, :status, :expires_in, :expires_at, "
                        " :created_at, :actioned_at, :archived_at, :actioned_by, "
                        " :rejection_reason, :decision_id, :risk_id, :trader_ip)"
                    ),
                    params,
                )
                # Save workspace link
                if session.workspace:
                    await db.execute(
                        text(
                            "INSERT INTO review_workspace "
                            "(review_id, workspace_json) "
                            "VALUES "
                            "(:review_id, :workspace_json)"
                        ),
                        {
                            "review_id": str(session.review_id),
                            "workspace_json": session.workspace.model_dump_json(),
                        },
                    )
            else:
                await db.execute(
                    text(
                        "UPDATE review_sessions SET "
                        "status = :status, actioned_at = :actioned_at, "
                        "archived_at = :archived_at, actioned_by = :actioned_by, "
                        "rejection_reason = :rejection_reason, trader_ip = :trader_ip "
                        "WHERE review_id = :review_id"
                    ),
                    params,
                )
                if session.workspace:
                    # Update workspace json
                    await db.execute(
                        text(
                            "UPDATE review_workspace SET "
                            "workspace_json = :workspace_json "
                            "WHERE review_id = :review_id"
                        ),
                        {
                            "review_id": str(session.review_id),
                            "workspace_json": session.workspace.model_dump_json(),
                        },
                    )
            await db.commit()

    async def get_session(self, review_id: UUID) -> ReviewSession | None:
        """Fetch a specific review session by ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM review_sessions WHERE review_id = :rid"),
                {"rid": str(review_id)},
            )
            row = result.mappings().fetchone()
            if row is None:
                return None

            ws_result = await db.execute(
                text("SELECT workspace_json FROM review_workspace WHERE review_id = :rid"),
                {"rid": str(review_id)},
            )
            ws_row = ws_result.fetchone()
            workspace_json = ws_row[0] if ws_row else None

            return _row_to_session(dict(row), workspace_json)

    async def get_session_by_correlation(self, correlation_id: UUID) -> ReviewSession | None:
        """Fetch a session by its correlation ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM review_sessions "
                    "WHERE correlation_id = :cid "
                    "ORDER BY created_at DESC LIMIT 1"
                ),
                {"cid": str(correlation_id)},
            )
            row = result.mappings().fetchone()
            if row is None:
                return None

            rid = str(row["review_id"])
            ws_result = await db.execute(
                text("SELECT workspace_json FROM review_workspace WHERE review_id = :rid"),
                {"rid": rid},
            )
            ws_row = ws_result.fetchone()
            workspace_json = ws_row[0] if ws_row else None

            return _row_to_session(dict(row), workspace_json)

    async def get_pending_session(self) -> ReviewSession | None:
        """Fetch the current pending review session."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM review_sessions "
                    "WHERE status = 'PENDING' "
                    "ORDER BY created_at DESC LIMIT 1"
                )
            )
            row = result.mappings().fetchone()
            if row is None:
                return None

            rid = str(row["review_id"])
            ws_result = await db.execute(
                text("SELECT workspace_json FROM review_workspace WHERE review_id = :rid"),
                {"rid": rid},
            )
            ws_row = ws_result.fetchone()
            workspace_json = ws_row[0] if ws_row else None

            return _row_to_session(dict(row), workspace_json)

    async def list_history(self, limit: int = 50, offset: int = 0) -> list[ReviewSession]:
        """List past review sessions."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM review_sessions "
                    "ORDER BY created_at DESC "
                    "LIMIT :limit OFFSET :offset"
                ),
                {"limit": limit, "offset": offset},
            )
            rows = result.mappings().fetchall()
            sessions = []
            for r in rows:
                rid = str(r["review_id"])
                ws_result = await db.execute(
                    text("SELECT workspace_json FROM review_workspace WHERE review_id = :rid"),
                    {"rid": rid},
                )
                ws_row = ws_result.fetchone()
                workspace_json = ws_row[0] if ws_row else None
                sessions.append(_row_to_session(dict(r), workspace_json))
            return sessions

    # ------------------------------------------------------------------
    # Actions & Audit Trail
    # ------------------------------------------------------------------

    async def save_action(self, record: ReviewActionRecord) -> None:
        """Insert a trader action record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO review_actions "
                    "(action_id, review_id, correlation_id, action, actor_id, trader_ip, notes, recorded_at) "
                    "VALUES "
                    "(:action_id, :review_id, :correlation_id, :action, :actor_id, :trader_ip, :notes, :recorded_at)"
                ),
                {
                    "action_id": str(record.action_id),
                    "review_id": str(record.review_id),
                    "correlation_id": str(record.correlation_id),
                    "action": record.action,
                    "actor_id": str(record.actor_id),
                    "trader_ip": record.trader_ip,
                    "notes": record.notes,
                    "recorded_at": record.recorded_at.isoformat(),
                },
            )
            await db.commit()

    async def save_audit(self, record: ReviewAuditRecord) -> None:
        """Insert an audit log entry."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO review_audit "
                    "(audit_id, review_id, correlation_id, action, actor_id, trader_ip, details, recorded_at, metadata_json) "
                    "VALUES "
                    "(:audit_id, :review_id, :correlation_id, :action, :actor_id, :trader_ip, :details, :recorded_at, :metadata_json)"
                ),
                {
                    "audit_id": str(record.audit_id),
                    "review_id": str(record.review_id),
                    "correlation_id": str(record.correlation_id),
                    "action": record.action,
                    "actor_id": str(record.actor_id) if record.actor_id else None,
                    "trader_ip": record.trader_ip,
                    "details": record.details,
                    "recorded_at": record.recorded_at.isoformat(),
                    "metadata_json": json.dumps(record.metadata),
                },
            )
            await db.commit()

    async def get_audit_trail(self, review_id: UUID) -> list[ReviewAuditRecord]:
        """Fetch audit trail for a review session."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM review_audit "
                    "WHERE review_id = :rid "
                    "ORDER BY recorded_at ASC"
                ),
                {"rid": str(review_id)},
            )
            rows = result.mappings().fetchall()
            return [_row_to_audit(dict(r)) for r in rows]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _session_to_params(session: ReviewSession) -> dict:
    return {
        "review_id": str(session.review_id),
        "correlation_id": str(session.correlation_id),
        "status": session.status,
        "expires_in": session.expires_in,
        "expires_at": session.expires_at.isoformat() if session.expires_at else None,
        "created_at": session.created_at.isoformat(),
        "actioned_at": session.actioned_at.isoformat() if session.actioned_at else None,
        "archived_at": session.archived_at.isoformat() if session.archived_at else None,
        "actioned_by": str(session.actioned_by) if session.actioned_by else None,
        "rejection_reason": session.rejection_reason,
        "decision_id": str(session.decision_id) if session.decision_id else None,
        "risk_id": str(session.risk_id) if session.risk_id else None,
        "trader_ip": session.trader_ip,
    }


def _row_to_session(row: dict, workspace_json: str | None) -> ReviewSession:
    workspace = None
    if workspace_json:
        workspace = ReviewWorkspace.model_validate_json(workspace_json)

    def _dt(val: str | None) -> datetime | None:
        if not val:
            return None
        if isinstance(val, datetime):
            return val.replace(tzinfo=UTC) if val.tzinfo is None else val
        return datetime.fromisoformat(val).replace(tzinfo=UTC)

    def _uuid(val: str | None) -> UUID | None:
        return UUID(val) if val else None

    return ReviewSession(
        review_id=UUID(str(row["review_id"])),
        correlation_id=UUID(str(row["correlation_id"])),
        status=row["status"],
        expires_in=int(row["expires_in"]),
        created_at=_dt(row.get("created_at")) or datetime.now(UTC),
        expires_at=_dt(row.get("expires_at")),
        actioned_at=_dt(row.get("actioned_at")),
        archived_at=_dt(row.get("archived_at")),
        actioned_by=_uuid(row.get("actioned_by")),
        rejection_reason=row.get("rejection_reason"),
        workspace=workspace,
        decision_id=_uuid(row.get("decision_id")),
        risk_id=_uuid(row.get("risk_id")),
        trader_ip=row.get("trader_ip"),
    )


def _row_to_audit(row: dict) -> ReviewAuditRecord:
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

    return ReviewAuditRecord(
        audit_id=UUID(str(row["audit_id"])),
        review_id=UUID(str(row["review_id"])),
        correlation_id=UUID(str(row["correlation_id"])),
        action=row["action"],
        actor_id=UUID(str(row["actor_id"])) if row.get("actor_id") else None,
        trader_ip=row.get("trader_ip"),
        details=row.get("details"),
        recorded_at=_dt(row.get("recorded_at")) or datetime.now(UTC),
        metadata=metadata,
    )
