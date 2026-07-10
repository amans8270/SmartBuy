"""market_data_engine

Revision ID: 980dd3762eed
Revises: f1cd742833ce
Create Date: 2026-07-10 19:34:27.376339+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op



revision: str = '980dd3762eed'
down_revision: str | None = 'f1cd742833ce'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply migration."""
    # 1. Add columns to ticks table
    op.add_column('ticks', sa.Column('bid', sa.Float(), nullable=True))
    op.add_column('ticks', sa.Column('ask', sa.Float(), nullable=True))
    op.add_column('ticks', sa.Column('bid_quantity', sa.Integer(), nullable=True))
    op.add_column('ticks', sa.Column('ask_quantity', sa.Integer(), nullable=True))
    op.add_column('ticks', sa.Column('atp', sa.Float(), nullable=True))
    op.add_column('ticks', sa.Column('exchange', sa.String(length=16), nullable=True))

    # 2. Create instruments table
    op.create_table(
        'instruments',
        sa.Column('instrument_id', sa.Uuid(), nullable=False),
        sa.Column('token', sa.String(length=64), nullable=False),
        sa.Column('symbol', sa.String(length=32), nullable=False),
        sa.Column('expiry', sa.Date(), nullable=True),
        sa.Column('strike', sa.Float(), nullable=True),
        sa.Column('option_type', sa.String(length=8), nullable=True),
        sa.Column('lot_size', sa.Integer(), nullable=False),
        sa.Column('exchange', sa.String(length=16), nullable=False),
        sa.Column('segment', sa.String(length=16), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('instrument_id')
    )
    op.create_index('ix_instruments_token', 'instruments', ['token'], unique=True)
    op.create_index('ix_instruments_symbol', 'instruments', ['symbol'], unique=False)
    op.create_index('ix_instruments_expiry', 'instruments', ['expiry'], unique=False)
    op.create_index('ix_instruments_strike', 'instruments', ['strike'], unique=False)
    op.create_index('ix_instruments_exchange', 'instruments', ['exchange'], unique=False)

    # 3. Create market_snapshots table
    op.create_table(
        'market_snapshots',
        sa.Column('market_snapshot_id', sa.Uuid(), nullable=False),
        sa.Column('symbol', sa.String(length=32), nullable=False),
        sa.Column('snapshot_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('replay_flag', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('market_snapshot_id')
    )
    op.create_index('ix_market_snapshots_symbol_timestamp', 'market_snapshots', ['symbol', 'snapshot_timestamp'], unique=False)

    # 4. Create market_events table
    op.create_table(
        'market_events',
        sa.Column('market_event_id', sa.Uuid(), nullable=False),
        sa.Column('event_type', sa.String(length=64), nullable=False),
        sa.Column('payload', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('market_event_id')
    )
    op.create_index('ix_market_events_event_type', 'market_events', ['event_type'], unique=False)


def downgrade() -> None:
    """Rollback migration."""
    # 1. Drop tables
    op.drop_index('ix_market_events_event_type', table_name='market_events')
    op.drop_table('market_events')

    op.drop_index('ix_market_snapshots_symbol_timestamp', table_name='market_snapshots')
    op.drop_table('market_snapshots')

    op.drop_index('ix_instruments_exchange', table_name='instruments')
    op.drop_index('ix_instruments_strike', table_name='instruments')
    op.drop_index('ix_instruments_expiry', table_name='instruments')
    op.drop_index('ix_instruments_symbol', table_name='instruments')
    op.drop_index('ix_instruments_token', table_name='instruments')
    op.drop_table('instruments')

    # 2. Drop columns from ticks table
    op.drop_column('ticks', 'exchange')
    op.drop_column('ticks', 'atp')
    op.drop_column('ticks', 'ask_quantity')
    op.drop_column('ticks', 'bid_quantity')
    op.drop_column('ticks', 'ask')
    op.drop_column('ticks', 'bid')

