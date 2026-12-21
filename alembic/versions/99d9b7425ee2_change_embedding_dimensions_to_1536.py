
"""change embedding dimensions to 1536

Revision ID: 99d9b7425ee2
Revises: cf502f489d02
"""

from typing import Sequence, Union

from alembic import op
from pgvector.sqlalchemy import Vector


revision: str = "99d9b7425ee2"
down_revision: Union[str, Sequence[str], None] = "cf502f489d02"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Existing 4096-dimensional embeddings cannot be reused.
    # They will be regenerated from the original chunk content.
    op.execute(
        "UPDATE document_chunks SET embedding = NULL"
    )

    # Change the embedding column to 1536 dimensions.
    op.alter_column(
        "document_chunks",
        "embedding",
        existing_type=Vector(4096),
        type_=Vector(1536),
        existing_nullable=True,
        postgresql_using="embedding::vector(1536)",
    )


def downgrade() -> None:
    # Change the embedding column back to 4096 dimensions.
    # Existing embeddings remain NULL and must be regenerated.
    op.alter_column(
        "document_chunks",
        "embedding",
        existing_type=Vector(1536),
        type_=Vector(4096),
        existing_nullable=True,
        postgresql_using="embedding::vector(4096)",
    )
