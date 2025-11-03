"""merge heads

Revision ID: c0a1b2d3e4f5
Revises: 55ffbb9dc616, b9f1d2c3a4e5
Create Date: 2025-11-03 00:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'c0a1b2d3e4f5'
down_revision: Union[str, Sequence[str], None] = 'b9f1d2c3a4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Merge migration - no DB changes."""
    pass


def downgrade() -> None:
    """Downgrade for merge (no-op)."""
    pass
