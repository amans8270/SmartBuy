"""strategy_intelligence_tables

Revision ID: b2c3d4e5f6a1
Revises: a1b2c3d4e5f6
Create Date: 2026-07-11 08:45:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = 'b2c3d4e5f6a1'
down_revision: str | None = 'a1b2c3d4e5f6'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. strategy_registry
    op.create_table(
        "strategy_registry",
        sa.Column("strategy_id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("supported_instruments", sa.JSON(), nullable=False),
        sa.Column("supported_timeframes", sa.JSON(), nullable=False),
        sa.Column("supported_market_regimes", sa.JSON(), nullable=False),
        sa.Column("entry_conditions", sa.JSON(), nullable=False),
        sa.Column("exit_conditions", sa.JSON(), nullable=False),
        sa.Column("min_market_quality", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("min_confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("min_liquidity", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("min_trend_strength", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("allowed_sessions", sa.JSON(), nullable=False),
        sa.Column("risk_profile", sa.String(32), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("status", sa.String(32), nullable=False, server_default="ENABLED"),
        sa.Column("configuration_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_strategy_registry_name", "strategy_registry", ["name"])

    # 2. strategy_versions
    op.create_table(
        "strategy_versions",
        sa.Column("version_id", sa.Uuid(), primary_key=True),
        sa.Column("strategy_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("rules_snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_strategy_versions_strategy_id_version", "strategy_versions", ["strategy_id", "version"])

    # 3. strategy_configuration
    op.create_table(
        "strategy_configuration",
        sa.Column("config_id", sa.Uuid(), primary_key=True),
        sa.Column("strategy_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("parameters", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 4. strategy_evaluations
    op.create_table(
        "strategy_evaluations",
        sa.Column("evaluation_id", sa.Uuid(), primary_key=True),
        sa.Column("strategy_id", sa.Uuid(), nullable=False),
        sa.Column("strategy_name", sa.String(128), nullable=False),
        sa.Column("eligible", sa.Boolean(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("reasons", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_strategy_evaluations_strategy_id_timestamp", "strategy_evaluations", ["strategy_id", "timestamp"])

    # 5. strategy_rankings
    op.create_table(
        "strategy_rankings",
        sa.Column("ranking_id", sa.Uuid(), primary_key=True),
        sa.Column("rankings", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_strategy_rankings_timestamp", "strategy_rankings", ["timestamp"])

    # 6. strategy_events
    op.create_table(
        "strategy_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_strategy_events_event_type_timestamp", "strategy_events", ["event_type", "timestamp"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("strategy_events")
    op.drop_table("strategy_rankings")
    op.drop_table("strategy_evaluations")
    op.drop_table("strategy_configuration")
    op.drop_table("strategy_versions")
    op.drop_table("strategy_registry")
