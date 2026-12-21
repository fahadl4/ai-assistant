
"""rename token count to word count

Revision ID: 19d3cf5f1369
Revises: 00df8e359e04
Create Date: 2026-12-11 07:37:24.333586

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers used by Alembic.
revision: str = "19d3cf5f1369"
down_revision: Union[str, Sequence[str], None] = "00df8e359e04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Rename token_count to word_count."""
    op.alter_column(
        "document_chunks",
        "token_count",
        new_column_name="word_count",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Rename word_count back to token_count."""
    op.alter_column(
        "document_chunks",
        "word_count",
        new_column_name="token_count",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )
