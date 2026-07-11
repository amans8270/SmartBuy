"""decision_tables

Revision ID: f6a1b2c3d4e5
Revises: e5f6a1b2c3d4
Create Date: 2026-07-11 09:20:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op


revision: str = 'f6a1b2c3d4e5'
down_revision: str | None = 'e5f6a1b2c3d4'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. decision_sessions
    op.create_table(
        "decision_sessions",
        sa.Column("session_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(64), nullable=False, server_default="IDLE"),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_decision_sessions_opportunity_id", "decision_sessions", ["opportunity_id"])
    op.create_index("ix_decision_sessions_status", "decision_sessions", ["status"])

    # 2. decision_reports
    op.create_table(
        "decision_reports",
        sa.Column("decision_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("recommendation", sa.String(64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("quality", sa.String(32), nullable=False),
        sa.Column("probability", sa.Float(), nullable=False),
        sa.Column("expected_rr", sa.Float(), nullable=False),
        sa.Column("reasoning", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("direction", sa.String(32), nullable=False),
        sa.Column("expected_holding_time", sa.String(64), nullable=False),
        sa.Column("expiry", sa.String(64), nullable=False),
        sa.Column("strike", sa.String(64), nullable=False),
        sa.Column("entry_zone", sa.String(128), nullable=False),
        sa.Column("stop_loss_suggestion", sa.Float(), nullable=False),
        sa.Column("target_suggestion", sa.Float(), nullable=False),
    )
    op.create_index("ix_decision_reports_opportunity_id", "decision_reports", ["opportunity_id"])

    # 3. decision_statistics
    op.create_table(
        "decision_statistics",
        sa.Column("stat_id", sa.Uuid(), primary_key=True),
        sa.Column("total_decisions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("buy_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sell_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wait_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reject_count", sa.Integer(), nullable=False, server_default="0"),
    )

    # 4. recommendation_history
    op.create_table(
        "recommendation_history",
        sa.Column("history_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("recommendation", sa.String(64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_recommendation_history_opportunity_id", "recommendation_history", ["opportunity_id"])

    # 5. decision_events
    op.create_table(
        "decision_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("decision_events")
    op.drop_table("recommendation_history")
    op.drop_table("decision_statistics")
    op.drop_table("decision_reports")
    op.drop_table("decision_sessions")
