
"""add storage path to documents

Revision ID: 4d94c22f21ff
Revises: 99d9b7425ee2
Create Date: 2026-12-21 17:56:38.051528

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '4d94c22f21ff'
down_revision: Union[str, Sequence[str], None] = '99d9b7425ee2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'documents',
        sa.Column('storage_path', sa.String(length=500), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('documents', 'storage_path')
