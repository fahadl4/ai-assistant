from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document_chunk import DocumentChunk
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
) -> list[DocumentChunk]:
    
    embeddings = await generate_embeddings([query])
    query_embedding = embeddings[0]

    vector_results = await vector_search(
        db=db,
        query_embedding=query_embedding,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=limit,
    )

    keyword_results = await keyword_search(
        db=db,
        query=query,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=limit,
    )

    results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
    )

    return results