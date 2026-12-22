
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
) -> list[dict]:
    """
    Search document chunks using vector similarity.

    Args:
        db: Database session used to execute the query.
        query_embedding: Embedding generated from the employee's question.
        user_id: ID of the currently authenticated user.
        is_super_admin: Whether the current user is a super admin.
        limit: Maximum number of matching chunks to return.

    Returns:
        A list of dictionaries containing:
        - chunk: The matching DocumentChunk object.
        - cosine_distance: Distance between query and chunk embeddings.
        - cosine_similarity: Similarity score derived from cosine distance.
        - filename: Original filename of the document.
    """

    # Calculate cosine distance between the employee's query embedding
    # and the embedding stored for each document chunk.
    #
    # Cosine distance measures how different two vectors are.
    # A smaller distance means the vectors are more similar.
    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    # Convert cosine distance into cosine similarity.
    #
    # Cosine similarity = 1 - cosine distance.
    # A higher similarity score means a closer match.
    similarity = 1 - distance

    # Build and execute the database query.
    #
    # We retrieve four things:
    # 1. The complete document chunk.
    # 2. Its cosine distance.
    # 3. Its cosine similarity.
    # 4. The original filename of its parent document.
    result = await db.execute(
        select(
            DocumentChunk,
            distance.label("cosine_distance"),
            similarity.label("cosine_similarity"),
            Document.original_filename,
        )

        # Join DocumentChunk with Document so we can retrieve
        # the original filename associated with each chunk.
        .join(
            Document,
            Document.document_id == DocumentChunk.document_id,
        )

        # Apply filters before retrieving search results.
        .where(
            # Ignore chunks that have been soft-deleted.
            DocumentChunk.deleted_at.is_(None),

            # Ignore chunks that do not have an embedding.
            DocumentChunk.embedding.is_not(None),

            # Ignore documents that have been soft-deleted.
            Document.deleted_at.is_(None),

            # Only retrieve documents the current user is allowed
            # to access. Super admin bypasses this restriction.
            document_access_condition(
                user_id=user_id,
                is_super_admin=is_super_admin,
            ),
        )

        # Sort by cosine distance in ascending order.
        # The closest and most similar chunks appear first.
        .order_by(distance.asc())

        # Limit the number of returned chunks.
        .limit(limit)
    )

    # Execute the query results and convert each database row
    # into a dictionary that includes the chunk and its scores.
    return [
        {
            "chunk": row[0],
            "cosine_distance": row[1],
            "cosine_similarity": row[2],
            "filename": row[3],
        }
        for row in result.all()
    ]
