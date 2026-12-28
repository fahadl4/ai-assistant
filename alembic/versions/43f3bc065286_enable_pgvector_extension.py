"""enable pgvector extension

Revision ID: 43f3bc065286
Revises: 4d94c22f21ff
Create Date: 2026-12-28 15:32:07.402187

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '43f3bc065286'
down_revision: Union[str, Sequence[str], None] = '4d94c22f21ff'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS vector;")
