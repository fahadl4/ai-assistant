
"""add soft delete to conversations and messages

Revision ID: 11ac308c42b0
Revises: 0a1e3f99409b
Create Date: 2026-12-28 20:17:36.783792
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers used by Alembic.
revision: str = "11ac308c42b0"
down_revision: Union[str, Sequence[str], None] = "0a1e3f99409b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Add soft-delete support to conversations and messages.

    A NULL deleted_at value means the record is active.
    A timestamp means the record has been soft-deleted.
    """

    # Add deleted_at to conversations.
    op.add_column(
        "conversations",
        sa.Column(
            "deleted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    # Add deleted_at to messages.
    op.add_column(
        "messages",
        sa.Column(
            "deleted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    """
    Remove soft-delete support.

    This removes the deleted_at columns.
    It does not delete conversation or message records.
    """

    # Remove deleted_at from messages.
    op.drop_column(
        "messages",
        "deleted_at",
    )

    # Remove deleted_at from conversations.
    op.drop_column(
        "conversations",
        "deleted_at",
    )
