"""merge all heads

Revision ID: merge_all_heads_20251103
Revises: 55ffbb9dc616, c0a1b2d3e4f5
Create Date: 2025-11-03 01:15:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'merge_all_heads_20251103'
down_revision: Union[str, Sequence[str], None] = ('55ffbb9dc616', 'c0a1b2d3e4f5')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Merge heads into a single linear head (no-op)."""
    pass


def downgrade() -> None:
    pass
