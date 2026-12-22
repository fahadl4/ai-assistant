
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.document_access import document_access_condition


async def keyword_search(
    db: AsyncSession,
    query: str,
    user_id: int,
    is_super_admin: bool = False,
    limit: int = 5,
) -> list[dict]:
    """
    Search document chunks using PostgreSQL full-text search.

    Returns:
        A list of dictionaries containing:
        - chunk: The matching DocumentChunk object.
        - keyword_score: PostgreSQL ts_rank relevance score.
        - filename: Original filename of the document.
    """

    # Convert the employee's question into a PostgreSQL full-text
    # search query. PostgreSQL applies English stemming and removes
    # common stop words.
    search_query = func.plainto_tsquery("english", query)

    # Use PostgreSQL's @@ operator to check whether a chunk's
    # search_vector matches the generated search query.
    condition = DocumentChunk.search_vector.op("@@")(search_query)

    # Calculate a relevance score for each matching chunk.
    # Higher ts_rank scores indicate stronger keyword relevance.
    rank = func.ts_rank(
        DocumentChunk.search_vector,
        search_query,
    ).label("keyword_score")

    # Build and execute the database query.
    #
    # Retrieve:
    # 1. The complete document chunk.
    # 2. Its keyword relevance score.
    # 3. The original filename of its parent document.
    stmt = (
        select(
            DocumentChunk,
            rank,
            Document.original_filename,
        )
        .join(
            Document,
            Document.document_id == DocumentChunk.document_id,
        )
        .where(
            # Only retrieve chunks matching the search query.
            condition,

            # Exclude soft-deleted chunks.
            DocumentChunk.deleted_at.is_(None),

            # Exclude soft-deleted documents.
            Document.deleted_at.is_(None),

            # Enforce document-level access permissions.
            document_access_condition(
                user_id=user_id,
                is_super_admin=is_super_admin,
            ),
        )

        # Sort by keyword relevance, highest score first.
        .order_by(rank.desc())

        # Return only the requested number of chunks.
        .limit(limit)
    )

    # Execute the SQL query asynchronously.
    result = await db.execute(stmt)

    # Convert each database row into a dictionary containing
    # the chunk, its keyword score, and its original filename.
    return [
        {
            "chunk": row[0],
            "keyword_score": row[1],
            "filename": row[2],
        }
        for row in result.all()
    ]
