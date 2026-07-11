"""debate_tables

Revision ID: e5f6a1b2c3d4
Revises: d4e5f6a1b2c3
Create Date: 2026-07-11 09:15:00.123456+00:00
"""

from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op


revision: str = 'e5f6a1b2c3d4'
down_revision: str | None = 'd4e5f6a1b2c3'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. debate_sessions
    op.create_table(
        "debate_sessions",
        sa.Column("session_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(64), nullable=False, server_default="IDLE"),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_debate_sessions_opportunity_id", "debate_sessions", ["opportunity_id"])
    op.create_index("ix_debate_sessions_status", "debate_sessions", ["status"])

    # 2. bull_cases
    op.create_table(
        "bull_cases",
        sa.Column("case_id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("arguments", sa.JSON(), nullable=False),
    )
    op.create_index("ix_bull_cases_session_id", "bull_cases", ["session_id"])

    # 3. bear_cases
    op.create_table(
        "bear_cases",
        sa.Column("case_id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("arguments", sa.JSON(), nullable=False),
    )
    op.create_index("ix_bear_cases_session_id", "bear_cases", ["session_id"])

    # 4. risk_cases
    op.create_table(
        "risk_cases",
        sa.Column("case_id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("risks", sa.JSON(), nullable=False),
    )
    op.create_index("ix_risk_cases_session_id", "risk_cases", ["session_id"])

    # 5. debate_reports
    op.create_table(
        "debate_reports",
        sa.Column("debate_id", sa.Uuid(), primary_key=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("bull_case", sa.JSON(), nullable=False),
        sa.Column("bear_case", sa.JSON(), nullable=False),
        sa.Column("risk_case", sa.JSON(), nullable=False),
        sa.Column("counter_evidence", sa.JSON(), nullable=False),
        sa.Column("consensus", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_debate_reports_opportunity_id", "debate_reports", ["opportunity_id"])


def downgrade() -> None:
    """Revert migration."""
    op.drop_table("debate_reports")
    op.drop_table("risk_cases")
    op.drop_table("bear_cases")
    op.drop_table("bull_cases")
    op.drop_table("debate_sessions")
