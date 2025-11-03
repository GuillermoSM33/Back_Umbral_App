"""add jobs table (manual)

Revision ID: b9f1d2c3a4e5
Revises: 871050bfdcc4
Create Date: 2025-11-03 00:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'b9f1d2c3a4e5'
down_revision: Union[str, Sequence[str], None] = '96f4f0fd74cb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: create jobs table."""
    op.create_table(
        'jobs',
        sa.Column('id', sa.String(length=64), primary_key=True, nullable=False),
        sa.Column('type', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default=sa.text("'pending'")),
        sa.Column('result', sa.Text(), nullable=True),
        sa.Column('created_at', postgresql.TIMESTAMP(), nullable=True),
        sa.Column('updated_at', postgresql.TIMESTAMP(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema: drop jobs table."""
    op.drop_table('jobs')
