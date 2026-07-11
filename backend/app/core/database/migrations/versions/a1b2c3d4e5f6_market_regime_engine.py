"""market_regime_engine

Revision ID: a1b2c3d4e5f6
Revises: e93140ad81df
Create Date: 2026-07-11 08:30:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = 'a1b2c3d4e5f6'
down_revision: str | None = 'e93140ad81df'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. Add new columns to market_regimes
    op.add_column("market_regimes", sa.Column("confidence", sa.Float(), nullable=True, server_default="100.0"))
    op.add_column("market_regimes", sa.Column("quality", sa.String(8), nullable=True, server_default="B"))
    op.add_column("market_regimes", sa.Column("risk", sa.String(32), nullable=True, server_default="MEDIUM"))
    op.add_column("market_regimes", sa.Column("trend_strength", sa.String(32), nullable=True, server_default="NONE"))
    op.add_column("market_regimes", sa.Column("momentum", sa.String(32), nullable=True, server_default="NONE"))
    op.add_column("market_regimes", sa.Column("liquidity", sa.String(32), nullable=True, server_default="GOOD"))

    # 2. regime_history
    op.create_table(
        "regime_history",
        sa.Column("history_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("old_regime", sa.String(64), nullable=False),
        sa.Column("new_regime", sa.String(64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_regime_history_symbol_timeframe_timestamp",
        "regime_history",
        ["symbol", "timeframe", "timestamp"],
    )

    # 3. regime_confidence
    op.create_table(
        "regime_confidence",
        sa.Column("confidence_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_regime_confidence_symbol_timeframe_timestamp",
        "regime_confidence",
        ["symbol", "timeframe", "timestamp"],
    )

    # 4. regime_events
    op.create_table(
        "regime_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_regime_events_symbol_timeframe_timestamp",
        "regime_events",
        ["symbol", "timeframe", "timestamp"],
    )

    # 5. market_quality_history
    op.create_table(
        "market_quality_history",
        sa.Column("quality_id", sa.Uuid(), primary_key=True),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("grade", sa.String(8), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_market_quality_history_symbol_timeframe_timestamp",
        "market_quality_history",
        ["symbol", "timeframe", "timestamp"],
    )


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("market_quality_history")
    op.drop_table("regime_events")
    op.drop_table("regime_confidence")
    op.drop_table("regime_history")
    
    op.drop_column("market_regimes", "confidence")
    op.drop_column("market_regimes", "quality")
    op.drop_column("market_regimes", "risk")
    op.drop_column("market_regimes", "trend_strength")
    op.drop_column("market_regimes", "momentum")
    op.drop_column("market_regimes", "liquidity")
