"""create event store

Revision ID: 0001_create_event_store
Revises:
Create Date: 2026-07-10 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_create_event_store"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the append-only event store table."""

    op.create_table(
        "event_store",
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("aggregate_id", sa.String(length=128), nullable=False),
        sa.Column("aggregate_type", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=128), nullable=False),
        sa.Column("event_version", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=True),
        sa.Column("causation_id", sa.Uuid(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index(
        "ix_event_store_aggregate",
        "event_store",
        ["aggregate_type", "aggregate_id", "event_version"],
    )
    op.create_index("ix_event_store_correlation_id", "event_store", ["correlation_id"])
    op.create_index("ix_event_store_occurred_at", "event_store", ["occurred_at"])


def downgrade() -> None:
    """Drop the append-only event store table."""

    op.drop_index("ix_event_store_occurred_at", table_name="event_store")
    op.drop_index("ix_event_store_correlation_id", table_name="event_store")
    op.drop_index("ix_event_store_aggregate", table_name="event_store")
    op.drop_table("event_store")
