"""research_tables

Revision ID: d4e5f6a1b2c3
Revises: c3d4e5f6a1b2
Create Date: 2026-07-11 09:10:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = 'd4e5f6a1b2c3'
down_revision: str | None = 'c3d4e5f6a1b2'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. research_sessions
    op.create_table(
        "research_sessions",
        sa.Column("session_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(64), nullable=False, server_default="IDLE"),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_research_sessions_opportunity_id", "research_sessions", ["opportunity_id"])
    op.create_index("ix_research_sessions_status", "research_sessions", ["status"])

    # 2. evidence_records
    op.create_table(
        "evidence_records",
        sa.Column("evidence_id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("agent_name", sa.String(64), nullable=False),
        sa.Column("finding", sa.String(256), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("importance", sa.String(32), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("supporting_data", sa.JSON(), nullable=False),
    )
    op.create_index("ix_evidence_records_session_id", "evidence_records", ["session_id"])

    # 3. evidence_graphs
    op.create_table(
        "evidence_graphs",
        sa.Column("graph_id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("nodes", sa.JSON(), nullable=False),
        sa.Column("edges", sa.JSON(), nullable=False),
    )

    # 4. agent_statistics
    op.create_table(
        "agent_statistics",
        sa.Column("stat_id", sa.Uuid(), primary_key=True),
        sa.Column("agent_name", sa.String(64), nullable=False, unique=True),
        sa.Column("precision", sa.Float(), nullable=False, server_default="0.85"),
        sa.Column("recall", sa.Float(), nullable=False, server_default="0.80"),
        sa.Column("accuracy", sa.Float(), nullable=False, server_default="0.82"),
        sa.Column("profitable_contribution", sa.Float(), nullable=False, server_default="0.50"),
        sa.Column("false_positive_rate", sa.Float(), nullable=False, server_default="0.10"),
        sa.Column("false_negative_rate", sa.Float(), nullable=False, server_default="0.12"),
    )

    # 5. agent_research_reports
    op.create_table(
        "agent_research_reports",
        sa.Column("report_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("selected_agents", sa.JSON(), nullable=False),
        sa.Column("overall_research_confidence", sa.Float(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("contradictions", sa.JSON(), nullable=False),
        sa.Column("missing_evidence", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_agent_research_reports_opportunity_id", "agent_research_reports", ["opportunity_id"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("agent_research_reports")
    op.drop_table("agent_statistics")
    op.drop_table("evidence_graphs")
    op.drop_table("evidence_records")
    op.drop_table("research_sessions")
