"""execution_engine_tables

Revision ID: a1b2c3d4e5f9
Revises: a1b2c3d4e5f8
Create Date: 2026-07-11 10:30:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op


revision: str = 'a1b2c3d4e5f9'
down_revision: str | None = 'a1b2c3d4e5f8'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. execution_sessions
    op.create_table(
        "execution_sessions",
        sa.Column("execution_id", sa.Uuid(), primary_key=True),
        sa.Column("trade_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("direction", sa.String(16), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("order_type", sa.String(32), nullable=False),
        sa.Column("price", sa.Float(), nullable=True),
        sa.Column("trigger_price", sa.Float(), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, default=0),
        sa.Column("idempotency_key", sa.String(128), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_execution_sessions_correlation_id", "execution_sessions", ["correlation_id"])
    op.create_index("ix_execution_sessions_status", "execution_sessions", ["status"])

    # 2. execution_history
    op.create_table(
        "execution_history",
        sa.Column("history_id", sa.Uuid(), primary_key=True),
        sa.Column("execution_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("old_status", sa.String(32), nullable=False),
        sa.Column("new_status", sa.String(32), nullable=False),
        sa.Column("transitioned_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_execution_history_execution_id", "execution_history", ["execution_id"])



    # 4. order_fills
    op.create_table(
        "order_fills",
        sa.Column("fill_id", sa.Uuid(), primary_key=True),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("execution_id", sa.Uuid(), nullable=False),
        sa.Column("broker_order_id", sa.String(64), nullable=False),
        sa.Column("fill_price", sa.Float(), nullable=False),
        sa.Column("fill_quantity", sa.Integer(), nullable=False),
        sa.Column("filled_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_order_fills_order_id", "order_fills", ["order_id"])

    # 5. execution_events
    op.create_table(
        "execution_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("event_name", sa.String(128), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 6. execution_locks
    op.create_table(
        "execution_locks",
        sa.Column("lock_id", sa.Uuid(), primary_key=True),
        sa.Column("execution_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("acquired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_execution_locks_correlation_id", "execution_locks", ["correlation_id"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("execution_locks")
    op.drop_table("execution_events")
    op.drop_table("order_fills")
    op.drop_table("execution_history")
    op.drop_table("execution_sessions")
