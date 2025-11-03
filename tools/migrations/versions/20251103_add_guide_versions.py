"""add guide_versions table

Revision ID: 20251103_add_guide_versions
Revises: merge_all_heads_20251103
Create Date: 2025-11-03 02:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20251103_add_guide_versions'
down_revision: Union[str, Sequence[str], None] = 'merge_all_heads_20251103'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'guide_versions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('guide_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=150), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('created_at', postgresql.TIMESTAMP(), nullable=True),
        sa.Column('author_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['guide_id'], ['guides.id'], name=op.f('guide_versions_guide_id_fkey')),
    )


def downgrade() -> None:
    op.drop_table('guide_versions')
