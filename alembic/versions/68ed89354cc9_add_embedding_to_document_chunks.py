
"""add embedding to document chunks

Revision ID: 68ed89354cc9
Revises: f23c0f5c8603
Create Date: 2026-12-15 15:43:33.042985

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import VECTOR


# revision identifiers, used by Alembic.
revision: str = "68ed89354cc9"
down_revision: Union[str, Sequence[str], None] = "f23c0f5c8603"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # The VECTOR type needs this. 43f3bc065286 also enables it, but runs later.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column(
        "document_chunks",
        sa.Column("embedding", VECTOR(dim=4096), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("document_chunks", "embedding")
