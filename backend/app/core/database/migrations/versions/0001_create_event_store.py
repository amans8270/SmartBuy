"""create event store, state transitions, audit logs, and dead letter queue.

Revision ID: 0001_create_event_store
Revises:
Create Date: 2026-07-10 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_create_event_store"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the append-only event store table."""

    op.create_table(
        "event_store",
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_name", sa.String(length=256), nullable=False),
        sa.Column("event_version", sa.String(length=32), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("causation_id", sa.Uuid(), nullable=True),
        sa.Column("source_module", sa.String(length=128), nullable=False),
        sa.Column("source_service", sa.String(length=128), nullable=True),
        sa.Column("aggregate_id", sa.Uuid(), nullable=True),
        sa.Column("payload", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index("ix_event_store_event_name", "event_store", ["event_name"])
    op.create_index("ix_event_store_timestamp", "event_store", ["timestamp"])
    op.create_index("ix_event_store_correlation_id", "event_store", ["correlation_id"])
    op.create_index("ix_event_store_causation_id", "event_store", ["causation_id"])
    op.create_index("ix_event_store_source_module", "event_store", ["source_module"])
    op.create_index("ix_event_store_aggregate_id", "event_store", ["aggregate_id"])

    # ------------------------------------------------------------------
    op.create_table(
        "state_transitions",
        sa.Column("transition_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_id", sa.Uuid(), nullable=False),
        sa.Column("correlation_id", sa.Uuid(), nullable=False),
        sa.Column("previous_state", sa.String(length=128), nullable=True),
        sa.Column("next_state", sa.String(length=128), nullable=False),
        sa.Column("trigger_event", sa.String(length=256), nullable=False),
        sa.Column("initiating_module", sa.String(length=128), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("transition_id"),
    )
    op.create_index("ix_state_transitions_workflow_id", "state_transitions", ["workflow_id"])
    op.create_index(
        "ix_state_transitions_correlation_id",
        "state_transitions",
        ["correlation_id"],
    )

    # ------------------------------------------------------------------
    op.create_table(
        "audit_logs",
        sa.Column("audit_id", sa.Uuid(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("module", sa.String(length=128), nullable=False),
        sa.Column("entity_type", sa.String(length=128), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=True),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("correlation_id", sa.Uuid(), nullable=True),
        sa.Column("request_id", sa.String(length=128), nullable=True),
        sa.Column("old_state", postgresql.JSONB(), nullable=True),
        sa.Column("new_state", postgresql.JSONB(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("audit_id"),
    )
    op.create_index("ix_audit_logs_timestamp", "audit_logs", ["timestamp"])
    op.create_index("ix_audit_logs_module", "audit_logs", ["module"])
    op.create_index("ix_audit_logs_correlation_id", "audit_logs", ["correlation_id"])

    # ------------------------------------------------------------------
    op.create_table(
        "dead_letter_queue",
        sa.Column("dlq_id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=True),
        sa.Column("original_event", postgresql.JSONB(), nullable=False),
        sa.Column("failure_reason", sa.Text(), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failure_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processing_module", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("dlq_id"),
    )


def downgrade() -> None:
    """Drop all event system tables in reverse order."""

    op.drop_table("dead_letter_queue")
    op.drop_index("ix_audit_logs_correlation_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_module", table_name="audit_logs")
    op.drop_index("ix_audit_logs_timestamp", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_state_transitions_correlation_id", table_name="state_transitions")
    op.drop_index("ix_state_transitions_workflow_id", table_name="state_transitions")
    op.drop_table("state_transitions")
    op.drop_index("ix_event_store_aggregate_id", table_name="event_store")
    op.drop_index("ix_event_store_source_module", table_name="event_store")
    op.drop_index("ix_event_store_causation_id", table_name="event_store")
    op.drop_index("ix_event_store_correlation_id", table_name="event_store")
    op.drop_index("ix_event_store_timestamp", table_name="event_store")
    op.drop_index("ix_event_store_event_name", table_name="event_store")
    op.drop_table("event_store")
