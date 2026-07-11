"""position_engine_tables

Revision ID: a1b2c3d4e5fa
Revises: a1b2c3d4e5f9
Create Date: 2026-07-11 12:00:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op


revision: str = 'a1b2c3d4e5fa'
down_revision: str | None = 'a1b2c3d4e5f9'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. position_events
    op.create_table(
        "position_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("event_name", sa.String(length=128), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 2. position_timeline
    op.create_table(
        "position_timeline",
        sa.Column("timeline_id", sa.Uuid(), primary_key=True),
        sa.Column("position_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("message", sa.String(length=256), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_position_timeline_position_id", "position_timeline", ["position_id"])

    # 3. position_metrics
    op.create_table(
        "position_metrics",
        sa.Column("metrics_id", sa.Uuid(), primary_key=True),
        sa.Column("position_id", sa.Uuid(), nullable=False),
        sa.Column("ltp", sa.Float(), nullable=False),
        sa.Column("bid", sa.Float(), nullable=False),
        sa.Column("ask", sa.Float(), nullable=False),
        sa.Column("spread", sa.Float(), nullable=False),
        sa.Column("delta", sa.Float(), nullable=False),
        sa.Column("gamma", sa.Float(), nullable=False),
        sa.Column("theta", sa.Float(), nullable=False),
        sa.Column("vega", sa.Float(), nullable=False),
        sa.Column("iv", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_position_metrics_position_id", "position_metrics", ["position_id"])

    # 4. pnl_history
    op.create_table(
        "pnl_history",
        sa.Column("pnl_id", sa.Uuid(), primary_key=True),
        sa.Column("position_id", sa.Uuid(), nullable=False),
        sa.Column("realized_pnl", sa.Float(), nullable=False, default=0.0),
        sa.Column("unrealized_pnl", sa.Float(), nullable=False, default=0.0),
        sa.Column("pnl_percent", sa.Float(), nullable=False, default=0.0),
        sa.Column("r_multiple", sa.Float(), nullable=False, default=0.0),
        sa.Column("mfe", sa.Float(), nullable=False, default=0.0),
        sa.Column("mae", sa.Float(), nullable=False, default=0.0),
        sa.Column("drawdown", sa.Float(), nullable=False, default=0.0),
        sa.Column("peak_profit", sa.Float(), nullable=False, default=0.0),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_pnl_history_position_id", "pnl_history", ["position_id"])

    # 5. stoploss_history
    op.create_table(
        "stoploss_history",
        sa.Column("sl_id", sa.Uuid(), primary_key=True),
        sa.Column("position_id", sa.Uuid(), nullable=False),
        sa.Column("old_sl", sa.Float(), nullable=False),
        sa.Column("new_sl", sa.Float(), nullable=False),
        sa.Column("reason", sa.String(length=256), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_stoploss_history_position_id", "stoploss_history", ["position_id"])

    # 6. trailing_history
    op.create_table(
        "trailing_history",
        sa.Column("trailing_id", sa.Uuid(), primary_key=True),
        sa.Column("position_id", sa.Uuid(), nullable=False),
        sa.Column("atr", sa.Float(), nullable=False),
        sa.Column("volatility", sa.Float(), nullable=False),
        sa.Column("trend_strength", sa.Float(), nullable=False),
        sa.Column("sl_moved", sa.Boolean(), nullable=False, default=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_trailing_history_position_id", "trailing_history", ["position_id"])

    # 7. exit_history
    op.create_table(
        "exit_history",
        sa.Column("exit_id", sa.Uuid(), primary_key=True),
        sa.Column("position_id", sa.Uuid(), nullable=False),
        sa.Column("exit_trigger", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=256), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exit_history_position_id", "exit_history", ["position_id"])

    # 8. scale_in_history
    op.create_table(
        "scale_in_history",
        sa.Column("scale_id", sa.Uuid(), primary_key=True),
        sa.Column("position_id", sa.Uuid(), nullable=False),
        sa.Column("added_qty", sa.Integer(), nullable=False),
        sa.Column("execution_request_id", sa.Uuid(), nullable=False),
        sa.Column("average_price", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scale_in_history_position_id", "scale_in_history", ["position_id"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("scale_in_history")
    op.drop_table("exit_history")
    op.drop_table("trailing_history")
    op.drop_table("stoploss_history")
    op.drop_table("pnl_history")
    op.drop_table("position_metrics")
    op.drop_table("position_timeline")
    op.drop_table("position_events")
