"""create_indicator_tables

Revision ID: e93140ad81df
Revises: 980dd3762eed
Create Date: 2026-07-11 02:00:00.123456+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = 'e93140ad81df'
down_revision: str | None = '980dd3762eed'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""

    # 1. indicator_values
    op.create_table(
        "indicator_values",
        sa.Column("indicator_value_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("indicator_name", sa.String(64), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_indicator_values_symbol_timeframe_timestamp",
        "indicator_values",
        ["symbol", "timeframe", "timestamp"],
    )
    op.create_index(
        "ix_indicator_values_name_version",
        "indicator_values",
        ["indicator_name", "version"],
    )

    # 2. indicator_versions
    op.create_table(
        "indicator_versions",
        sa.Column("version_id", sa.Uuid(), primary_key=True),
        sa.Column("indicator_name", sa.String(64), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("dependencies", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_indicator_versions_indicator_name", "indicator_versions", ["indicator_name"])

    # 3. market_quality
    op.create_table(
        "market_quality",
        sa.Column("quality_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("trend_strength", sa.Float(), nullable=False),
        sa.Column("momentum_strength", sa.Float(), nullable=False),
        sa.Column("volatility_score", sa.Float(), nullable=False),
        sa.Column("liquidity_score", sa.Float(), nullable=False),
        sa.Column("participation_score", sa.Float(), nullable=False),
        sa.Column("market_quality_score", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_market_quality_symbol_timeframe_timestamp",
        "market_quality",
        ["symbol", "timeframe", "timestamp"],
    )

    # 4. option_indicators
    op.create_table(
        "option_indicators",
        sa.Column("option_indicator_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pcr", sa.Float(), nullable=True),
        sa.Column("oi_change", sa.Float(), nullable=True),
        sa.Column("max_pain", sa.Float(), nullable=True),
        sa.Column("call_writing", sa.Float(), nullable=True),
        sa.Column("put_writing", sa.Float(), nullable=True),
        sa.Column("iv_rank", sa.Float(), nullable=True),
        sa.Column("iv_percentile", sa.Float(), nullable=True),
        sa.Column("oi_build_up", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_option_indicators_symbol_timestamp",
        "option_indicators",
        ["symbol", "timestamp"],
    )

    # 5. greeks
    op.create_table(
        "greeks",
        sa.Column("greek_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("strike_price", sa.Float(), nullable=False),
        sa.Column("option_type", sa.String(8), nullable=False),
        sa.Column("delta", sa.Float(), nullable=False),
        sa.Column("gamma", sa.Float(), nullable=False),
        sa.Column("theta", sa.Float(), nullable=False),
        sa.Column("vega", sa.Float(), nullable=False),
        sa.Column("rho", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_greeks_symbol_timestamp_strike",
        "greeks",
        ["symbol", "timestamp", "strike_price"],
    )

    # 6. indicator_events
    op.create_table(
        "indicator_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("event_name", sa.String(64), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_indicator_events_symbol_timeframe_timestamp",
        "indicator_events",
        ["symbol", "timeframe", "timestamp"],
    )


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("indicator_events")
    op.drop_table("greeks")
    op.drop_table("option_indicators")
    op.drop_table("market_quality")
    op.drop_table("indicator_versions")
    op.drop_table("indicator_values")
