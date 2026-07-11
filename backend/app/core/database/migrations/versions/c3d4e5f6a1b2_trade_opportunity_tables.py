"""trade_opportunity_tables

Revision ID: c3d4e5f6a1b2
Revises: b2c3d4e5f6a1
Create Date: 2026-07-11 08:58:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = 'c3d4e5f6a1b2'
down_revision: str | None = 'b2c3d4e5f6a1'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. trade_opportunities
    op.create_table(
        "trade_opportunities",
        sa.Column("opportunity_id", sa.Uuid(), primary_key=True),
        sa.Column("instrument", sa.String(64), nullable=False),
        sa.Column("option", sa.String(64), nullable=False),
        sa.Column("strategy", sa.String(128), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(64), nullable=False, server_default="NEW"),
        sa.Column("market_regime", sa.String(128), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_trade_opportunities_instrument", "trade_opportunities", ["instrument"])
    op.create_index("ix_trade_opportunities_created_at", "trade_opportunities", ["created_at"])

    # 2. opportunity_history
    op.create_table(
        "opportunity_history",
        sa.Column("history_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("old_status", sa.String(64), nullable=False),
        sa.Column("new_status", sa.String(64), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_opportunity_history_opportunity_id_timestamp", "opportunity_history", ["opportunity_id", "timestamp"])

    # 3. opportunity_events
    op.create_table(
        "opportunity_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_opportunity_events_event_type_timestamp", "opportunity_events", ["event_type", "timestamp"])

    # 4. opportunity_scores
    op.create_table(
        "opportunity_scores",
        sa.Column("score_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("strategy_alignment", sa.Float(), nullable=False),
        sa.Column("market_quality", sa.Float(), nullable=False),
        sa.Column("trend_strength", sa.Float(), nullable=False),
        sa.Column("liquidity", sa.Float(), nullable=False),
        sa.Column("option_flow", sa.Float(), nullable=False),
        sa.Column("volatility", sa.Float(), nullable=False),
        sa.Column("volume_confirmation", sa.Float(), nullable=False),
        sa.Column("structural_confirmation", sa.Float(), nullable=False),
    )

    # 5. opportunity_archive
    op.create_table(
        "opportunity_archive",
        sa.Column("archive_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_opportunity_archive_archived_at", "opportunity_archive", ["archived_at"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("opportunity_archive")
    op.drop_table("opportunity_scores")
    op.drop_table("opportunity_events")
    op.drop_table("opportunity_history")
    op.drop_table("trade_opportunities")
