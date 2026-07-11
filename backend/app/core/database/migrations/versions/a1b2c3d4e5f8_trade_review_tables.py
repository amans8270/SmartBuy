"""trade_review_tables

Revision ID: a1b2c3d4e5f8
Revises: a1b2c3d4e5f7
Create Date: 2026-07-11 10:00:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op


revision: str = 'a1b2c3d4e5f8'
down_revision: str | None = 'a1b2c3d4e5f7'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. review_sessions
    op.create_table(
        "review_sessions",
        sa.Column("review_id", sa.Uuid(), primary_key=True),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("expires_in", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actioned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actioned_by", sa.Uuid(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("decision_id", sa.Uuid(), nullable=True),
        sa.Column("risk_id", sa.Uuid(), nullable=True),
        sa.Column("trader_ip", sa.String(45), nullable=True),
    )
    op.create_index("ix_review_sessions_correlation_id", "review_sessions", ["correlation_id"])
    op.create_index("ix_review_sessions_status", "review_sessions", ["status"])

    # 2. review_workspace
    op.create_table(
        "review_workspace",
        sa.Column("review_id", sa.Uuid(), primary_key=True),
        sa.Column("workspace_json", sa.Text(), nullable=False),
    )

    # 3. review_actions
    op.create_table(
        "review_actions",
        sa.Column("action_id", sa.Uuid(), primary_key=True),
        sa.Column("review_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("trader_ip", sa.String(45), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_review_actions_review_id", "review_actions", ["review_id"])

    # 4. review_audit
    op.create_table(
        "review_audit",
        sa.Column("audit_id", sa.Uuid(), primary_key=True),
        sa.Column("review_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("trader_ip", sa.String(45), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_review_audit_review_id", "review_audit", ["review_id"])

    # 5. review_events
    op.create_table(
        "review_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("event_name", sa.String(128), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("review_events")
    op.drop_table("review_audit")
    op.drop_table("review_actions")
    op.drop_table("review_workspace")
    op.drop_table("review_sessions")
