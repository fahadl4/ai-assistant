
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.embeddings.embedding_service import generate_embeddings
from app.rag.retrieval.keyword_search import keyword_search
from app.rag.retrieval.rank_fusion import reciprocal_rank_fusion
from app.rag.retrieval.vector_search import vector_search


async def hybrid_search(
    db: AsyncSession,
    query: str,
    user_id: int,
    is_super_admin: bool = False,
    limit: int = 5,
) -> list[dict]:
    """
    Perform hybrid search using vector search and keyword search.

    Returns:
        A list of dictionaries containing:
        - chunk
        - filename
        - cosine_distance
        - cosine_similarity
        - keyword_score
        - rrf_score
    """

    # Convert the employee's question into an embedding.
    # We pass a list because generate_embeddings accepts multiple texts.
    embeddings = await generate_embeddings([query])

    # Extract the embedding generated for our single query.
    query_embedding = embeddings[0]

    # Perform vector search using the query embedding.
    # Results include cosine distance, similarity, and filename.
    vector_results = await vector_search(
        db=db,
        query_embedding=query_embedding,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=limit,
    )

    # Perform PostgreSQL full-text keyword search.
    # Results include keyword relevance scores and filenames.
    keyword_results = await keyword_search(
        db=db,
        query=query,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=limit,
    )

    # Combine both search rankings using Reciprocal Rank Fusion.
    # RRF preserves the individual search scores and adds a combined score.
    results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
    )

    # Return the combined results in descending RRF score order.
    return results
