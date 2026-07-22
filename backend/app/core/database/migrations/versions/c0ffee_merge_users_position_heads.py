"""merge users and position heads

Revision ID: c0ffee000001
Revises: a1b2c3d4e5fa, a1b2c3d4e5fb
Create Date: 2026-07-21 16:15:00.000000
"""

from typing import Sequence, Union

revision: str = "c0ffee000001"
down_revision: Union[str, tuple[str, ...], None] = ("a1b2c3d4e5fa", "a1b2c3d4e5fb")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
