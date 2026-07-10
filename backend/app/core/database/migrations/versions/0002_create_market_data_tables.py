"""create market data and regime tables.

Revision ID: 0002_create_market_data_tables
Revises: 0001_create_event_store
Create Date: 2026-07-10 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_create_market_data_tables"
down_revision: str | None = "0001_create_event_store"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create market data tables."""

    op.create_table(
        "candles",
        sa.Column("candle_id", sa.Uuid(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("open", sa.Float(), nullable=False),
        sa.Column("high", sa.Float(), nullable=False),
        sa.Column("low", sa.Float(), nullable=False),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("volume", sa.Integer(), nullable=False),
        sa.Column("oi", sa.Integer(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("candle_id"),
        sa.UniqueConstraint("symbol", "timeframe", "timestamp", name="uq_candles_symbol_tf_ts"),
    )
    op.create_index(
        "ix_candles_symbol_timeframe_timestamp",
        "candles",
        ["symbol", "timeframe", "timestamp"],
    )

    op.create_table(
        "ticks",
        sa.Column("tick_id", sa.Uuid(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("volume", sa.Integer(), nullable=False),
        sa.Column("oi", sa.Integer(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("tick_id", "timestamp"),
        postgresql_partition_by="RANGE (timestamp)",
    )
    op.create_index("ix_ticks_symbol_timestamp", "ticks", ["symbol", "timestamp"])

    op.create_table(
        "option_chains",
        sa.Column("option_chain_id", sa.Uuid(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("snapshot_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("option_chain_id"),
    )
    op.create_index(
        "ix_option_chains_symbol_snapshot",
        "option_chains",
        ["symbol", "snapshot_timestamp"],
    )

    op.create_table(
        "market_sessions",
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("close_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("session_date"),
    )

    op.create_table(
        "market_regimes",
        sa.Column("regime_id", sa.Uuid(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("regime", sa.String(length=64), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.PrimaryKeyConstraint("regime_id"),
    )
    op.create_index(
        "ix_market_regimes_symbol_timeframe_timestamp",
        "market_regimes",
        ["symbol", "timeframe", "timestamp"],
    )


def downgrade() -> None:
    """Drop market data tables."""

    op.drop_index("ix_market_regimes_symbol_timeframe_timestamp", table_name="market_regimes")
    op.drop_table("market_regimes")
    op.drop_table("market_sessions")
    op.drop_index("ix_option_chains_symbol_snapshot", table_name="option_chains")
    op.drop_table("option_chains")
    op.drop_index("ix_ticks_symbol_timestamp", table_name="ticks")
    op.drop_table("ticks")
    op.drop_index("ix_candles_symbol_timeframe_timestamp", table_name="candles")
    op.drop_table("candles")
