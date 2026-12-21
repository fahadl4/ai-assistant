
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.document_access import document_access_condition


async def vector_search(
    db: AsyncSession,
    query_embedding: list[float],
    user_id: int,
    is_super_admin: bool = False,
    limit: int = 5,
) -> list[DocumentChunk]:

    # Build and execute a SELECT query to retrieve document chunks.
    result = await db.execute(
        select(DocumentChunk)
        .join(
            Document,
            Document.document_id == DocumentChunk.document_id,
        )
        .where(
            # Exclude soft-deleted chunks.
            DocumentChunk.deleted_at.is_(None),

            # Exclude chunks without embeddings.
            DocumentChunk.embedding.is_not(None),

            # Exclude soft-deleted documents.
            Document.deleted_at.is_(None),

            # Only retrieve documents the current user can access.
            document_access_condition(
                user_id=user_id,
                is_super_admin=is_super_admin,
            ),
        )

        # Calculate cosine distance.
        # Smaller distance means greater similarity.
        .order_by(
            DocumentChunk.embedding.cosine_distance(query_embedding)
        )

        # Return only the requested number of chunks.
        .limit(limit)
    )

    # Extract and return DocumentChunk objects.
    return result.scalars().all()
