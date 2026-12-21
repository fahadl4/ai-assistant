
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
) -> list[DocumentChunk]:

    # Convert the user's search text into a PostgreSQL full-text search query.
    # PostgreSQL applies English stemming and removes stop words.
    search_query = func.plainto_tsquery("english", query)

    # Use PostgreSQL's @@ operator to check whether a chunk's search_vector
    # matches the generated search query.
    condition = DocumentChunk.search_vector.op("@@")(search_query)

    # Build a SELECT statement and join each chunk to its parent document.
    stmt = (
        select(DocumentChunk)
        .join(
            Document,
            Document.document_id == DocumentChunk.document_id,
        )
        .where(
            # Only retrieve chunks matching the full-text search query.
            condition,

            # Exclude soft-deleted chunks.
            DocumentChunk.deleted_at.is_(None),

            # Exclude soft-deleted parent documents.
            Document.deleted_at.is_(None),

            # Only retrieve documents the current user can access.
            document_access_condition(
                user_id=user_id,
                is_super_admin=is_super_admin,
            ),
        )
    )

    # Calculate a relevance score for each matching chunk.
    # Higher ts_rank scores indicate more relevant matches.
    rank = func.ts_rank(
        DocumentChunk.search_vector,
        search_query,
    ).label("rank")

    # Include the relevance score in the SELECT statement.
    # Sort results from highest to lowest relevance and limit the results.
    stmt = stmt.add_columns(rank).order_by(rank.desc()).limit(limit)

    # Execute the SQL query asynchronously.
    result = await db.execute(stmt)

    # Extract DocumentChunk objects from the query results.
    # scalars() returns the first selected column (DocumentChunk),
    # ignoring the additional rank column.
    chunks = result.scalars().all()

    return chunks
