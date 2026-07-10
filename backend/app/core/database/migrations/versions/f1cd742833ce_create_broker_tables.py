"""create_broker_tables

Revision ID: f1cd742833ce
Revises: 0002_create_market_data_tables
Create Date: 2026-07-10 19:09:14.114148+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = 'f1cd742833ce'
down_revision: str | None = '0002_create_market_data_tables'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""

    # 1. broker_tokens
    op.create_table(
        "broker_tokens",
        sa.Column("client_id", sa.String(128), primary_key=True),
        sa.Column("access_token", sa.Text(), nullable=False),
        sa.Column("refresh_token", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 2. broker_orders
    op.create_table(
        "broker_orders",
        sa.Column("order_id", sa.Uuid(), primary_key=True),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("symbol", sa.String(64), nullable=False),
        sa.Column("direction", sa.String(8), nullable=False),
        sa.Column("order_type", sa.String(16), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("price", sa.Float(), nullable=True),
        sa.Column("trigger_price", sa.Float(), nullable=True),
        sa.Column("broker_order_id", sa.String(128), nullable=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("filled_price", sa.Float(), nullable=True),
        sa.Column("filled_quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tag", sa.String(64), nullable=False, server_default="SmartBuy"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_broker_orders_correlation_id", "broker_orders", ["correlation_id"])
    op.create_index("ix_broker_orders_broker_order_id", "broker_orders", ["broker_order_id"])

    # 3. broker_positions
    op.create_table(
        "broker_positions",
        sa.Column("position_key", sa.String(128), primary_key=True),
        sa.Column("symbol", sa.String(64), nullable=False),
        sa.Column("option_type", sa.String(8), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("entry_price", sa.Float(), nullable=False),
        sa.Column("current_price", sa.Float(), nullable=False),
        sa.Column("pnl", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("realized_pnl", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("unrealized_pnl", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 4. broker_holdings
    op.create_table(
        "broker_holdings",
        sa.Column("holding_id", sa.String(128), primary_key=True),
        sa.Column("symbol", sa.String(64), nullable=False),
        sa.Column("average_price", sa.Float(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("current_value", sa.Float(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5. broker_sessions
    op.create_table(
        "broker_sessions",
        sa.Column("session_id", sa.Uuid(), primary_key=True),
        sa.Column("client_id", sa.String(128), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("active_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 6. broker_health
    op.create_table(
        "broker_health",
        sa.Column("service_name", sa.String(128), primary_key=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 7. broker_sync_log
    op.create_table(
        "broker_sync_log",
        sa.Column("sync_id", sa.Uuid(), primary_key=True),
        sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("records_synced", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("sync_time", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    """Rollback migration."""

    op.drop_table("broker_sync_log")
    op.drop_table("broker_health")
    op.drop_table("broker_sessions")
    op.drop_table("broker_holdings")
    op.drop_table("broker_positions")
    op.drop_index("ix_broker_orders_broker_order_id", table_name="broker_orders")
    op.drop_index("ix_broker_orders_correlation_id", table_name="broker_orders")
    op.drop_table("broker_orders")
    op.drop_table("broker_tokens")
