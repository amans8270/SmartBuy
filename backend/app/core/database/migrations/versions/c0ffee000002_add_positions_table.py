"""add positions core table missing from position engine migration

Revision ID: c0ffee000002
Revises: c0ffee000001
Create Date: 2026-07-21 16:50:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c0ffee000002"
down_revision: str | None = "c0ffee000001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "positions",
        sa.Column("position_id", sa.Uuid(), primary_key=True),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("symbol", sa.String(length=64), nullable=False),
        sa.Column("option_type", sa.String(length=8), nullable=False),
        sa.Column("strike_price", sa.Float(), nullable=False),
        sa.Column("entry_price", sa.Float(), nullable=False),
        sa.Column("current_price", sa.Float(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("initial_stop_loss", sa.Float(), nullable=False),
        sa.Column("current_stop_loss", sa.Float(), nullable=False),
        sa.Column("target_1", sa.Float(), nullable=False),
        sa.Column("target_2", sa.Float(), nullable=True),
        sa.Column("pnl", sa.Float(), nullable=False, server_default="0"),
        sa.Column("pnl_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("highest_price_since_entry", sa.Float(), nullable=False, server_default="0"),
        sa.Column("lowest_price_since_entry", sa.Float(), nullable=False, server_default="999999"),
        sa.Column("entry_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("exit_price", sa.Float(), nullable=True),
        sa.Column("exit_reason", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_positions_correlation_id", "positions", ["correlation_id"])
    op.create_index("ix_positions_status", "positions", ["status"])


def downgrade() -> None:
    op.drop_index("ix_positions_status", table_name="positions")
    op.drop_index("ix_positions_correlation_id", table_name="positions")
    op.drop_table("positions")
