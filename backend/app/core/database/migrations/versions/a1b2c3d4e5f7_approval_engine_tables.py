"""approval_engine_tables

Revision ID: a1b2c3d4e5f7
Revises: f6a1b2c3d4e5
Create Date: 2026-07-11 09:40:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op


revision: str = 'a1b2c3d4e5f7'
down_revision: str | None = 'f6a1b2c3d4e5'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. approval_sessions
    op.create_table(
        "approval_sessions",
        sa.Column("approval_id", sa.Uuid(), primary_key=True),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("expires_in", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expired_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by", sa.Uuid(), nullable=True),
        sa.Column("rejected_by", sa.Uuid(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("trade_card_json", sa.Text(), nullable=True),
        sa.Column("risk_summary_json", sa.Text(), nullable=True),
        sa.Column("evidence_summary_json", sa.Text(), nullable=True),
        sa.Column("decision_id", sa.Uuid(), nullable=True),
        sa.Column("risk_id", sa.Uuid(), nullable=True),
        sa.Column("trader_ip", sa.String(45), nullable=True),
    )
    op.create_index("ix_approval_sessions_correlation_id", "approval_sessions", ["correlation_id"])
    op.create_index("ix_approval_sessions_status", "approval_sessions", ["status"])

    # 2. approval_history
    op.create_table(
        "approval_history",
        sa.Column("history_id", sa.Uuid(), primary_key=True),
        sa.Column("approval_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("old_status", sa.String(32), nullable=False),
        sa.Column("new_status", sa.String(32), nullable=False),
        sa.Column("transitioned_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_approval_history_approval_id", "approval_history", ["approval_id"])

    # 3. approval_audit
    op.create_table(
        "approval_audit",
        sa.Column("audit_id", sa.Uuid(), primary_key=True),
        sa.Column("approval_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("trader_ip", sa.String(45), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("decision_id", sa.Uuid(), nullable=True),
        sa.Column("risk_id", sa.Uuid(), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_approval_audit_approval_id", "approval_audit", ["approval_id"])

    # 4. approval_events
    op.create_table(
        "approval_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("event_name", sa.String(128), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5. workflow_locks
    op.create_table(
        "workflow_locks",
        sa.Column("lock_id", sa.Uuid(), primary_key=True),
        sa.Column("approval_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("acquired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("holder", sa.String(64), nullable=False),
    )
    op.create_index("ix_workflow_locks_correlation_id", "workflow_locks", ["correlation_id"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("workflow_locks")
    op.drop_table("approval_events")
    op.drop_table("approval_audit")
    op.drop_table("approval_history")
    op.drop_table("approval_sessions")
