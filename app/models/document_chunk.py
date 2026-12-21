
from datetime import datetime
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import Computed, DateTime, ForeignKey, Index, Text, func, text
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.models.document import Document


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    # Define database indexes and constraints.
    __table_args__ = (
        # Prevent duplicate active chunk positions within the same document.
        # Soft-deleted chunks are excluded from this unique constraint.
        Index(
            "uq_active_document_chunk_index",
            "document_id",
            "chunk_index",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),

        # Speed up queries that retrieve chunks belonging to a document.
        Index(
            "ix_document_chunks_document_id",
            "document_id",
        ),
    )

    # Unique primary key identifying each chunk record.
    chunk_id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key linking this chunk to its parent document.
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.document_id"),
        nullable=False,
    )

    # Position of this chunk within its parent document.
    # For example: 0, 1, 2, 3...
    chunk_index: Mapped[int] = mapped_column(nullable=False)

    # Actual text content used for keyword and semantic search.
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Number of words contained in this chunk.
    word_count: Mapped[int] = mapped_column(nullable=False)

    # Numerical representation of the chunk's meaning.
    # Each embedding contains 4096 floating-point values.
    # Nullable allows existing chunks to exist before embeddings
    # have been generated or backfilled.
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(1536),
        nullable=True,
    )

    search_vector: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', content)",
            persisted=True,
        ),
        nullable=True,
    )

    # Automatically records when the chunk is created.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Soft deletion timestamp.
    # NULL means the chunk has not been deleted.
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationship to the parent Document model.
    # Allows accessing the document through chunk.document.
    document: Mapped["Document"] = relationship(
        back_populates="chunks",
    )
