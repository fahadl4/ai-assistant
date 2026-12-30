
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.rag.embeddings.embedding_service import generate_embeddings
from app.rag.retrieval.document_access import document_access_condition
from app.rag.retrieval.keyword_search import keyword_search
from app.rag.retrieval.vector_search import vector_search


# Maximum number of complete documents returned to the LLM.
DEFAULT_DOCUMENT_LIMIT = 3

# Retrieve more chunks than documents to give document ranking
# enough candidates from both vector and keyword search.
CHUNK_SEARCH_LIMIT = 20

# RRF constant, matching the existing rank_fusion.py.
RRF_K = 60

# Maximum amount of text sent for an individual document.
MAX_DOCUMENT_CHARS = 100_000


async def document_search(
    db: AsyncSession,
    query: str,
    user_id: int,
    is_super_admin: bool = False,
    limit: int = DEFAULT_DOCUMENT_LIMIT,
) -> list[dict]:
    """
    Search authorized company documents and return their full Markdown.

    Chunks are used only to identify and rank relevant documents.
    The complete Markdown content is then loaded for the top documents.

    Args:
        db: Database session.
        query: Employee's search question.
        user_id: Authenticated employee's ID.
        is_super_admin: Whether the employee is a super admin.
        limit: Maximum number of complete documents to return.

    Returns:
        A list of dictionaries containing:
        - document_id
        - filename
        - content
        - rrf_score
    """

    # Do not perform searches for an empty query.
    if not query.strip():
        return []

    if limit < 1:
        return []

    # Generate an embedding for the employee's question.
    embeddings = await generate_embeddings([query])

    if not embeddings:
        return []

    query_embedding = embeddings[0]

    # --------------------------------------------------
    # 1. VECTOR SEARCH
    # --------------------------------------------------

    vector_results = await vector_search(
        db=db,
        query_embedding=query_embedding,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=CHUNK_SEARCH_LIMIT,
    )

    # --------------------------------------------------
    # 2. KEYWORD SEARCH
    # --------------------------------------------------

    keyword_results = await keyword_search(
        db=db,
        query=query,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=CHUNK_SEARCH_LIMIT,
    )

    # --------------------------------------------------
    # 3. CONVERT CHUNK RANKINGS INTO DOCUMENT RANKINGS
    # --------------------------------------------------

    # Keep only the first (best-ranked) occurrence of each
    # document in each search result list.
    #
    # This prevents a document with many matching chunks
    # from appearing multiple times in the document ranking.

    def get_document_ranking(results: list[dict]) -> list[int]:
        document_ids = []
        seen_document_ids = set()

        for result in results:
            document_id = result["chunk"].document_id

            if document_id not in seen_document_ids:
                seen_document_ids.add(document_id)
                document_ids.append(document_id)

        return document_ids

    vector_document_ranking = get_document_ranking(vector_results)
    keyword_document_ranking = get_document_ranking(keyword_results)

    # --------------------------------------------------
    # 4. APPLY RECIPROCAL RANK FUSION AT DOCUMENT LEVEL
    # --------------------------------------------------

    document_scores = {}

    # Add contributions from vector search.
    for rank, document_id in enumerate(
        vector_document_ranking,
        start=1,
    ):
        document_scores[document_id] = (
            document_scores.get(document_id, 0)
            + 1 / (RRF_K + rank)
        )

    # Add contributions from keyword search.
    for rank, document_id in enumerate(
        keyword_document_ranking,
        start=1,
    ):
        document_scores[document_id] = (
            document_scores.get(document_id, 0)
            + 1 / (RRF_K + rank)
        )

    # Sort document IDs by their combined RRF scores.
    ranked_document_ids = sorted(
        document_scores,
        key=document_scores.get,
        reverse=True,
    )

    # Keep only the requested number of documents.
    top_document_ids = ranked_document_ids[:limit]

    if not top_document_ids:
        return []

    # --------------------------------------------------
    # 5. LOAD COMPLETE AUTHORIZED DOCUMENTS
    # --------------------------------------------------

    # IMPORTANT:
    # Apply permission filtering again when loading the full
    # documents. Never rely only on the earlier chunk searches.

    result = await db.execute(
        select(Document).where(
            Document.document_id.in_(top_document_ids),

            # Exclude soft-deleted documents.
            Document.deleted_at.is_(None),

            # Enforce the employee's document permissions.
            document_access_condition(
                user_id=user_id,
                is_super_admin=is_super_admin,
            ),
        )
    )

    documents = result.scalars().all()

    # Create a lookup so we can preserve the RRF ranking order.
    documents_by_id = {
        document.document_id: document
        for document in documents
    }

    # --------------------------------------------------
    # 6. PREPARE FULL DOCUMENT RESULTS
    # --------------------------------------------------

    search_results = []

    for document_id in top_document_ids:
        document = documents_by_id.get(document_id)

        # Skip documents that are no longer available or
        # are not accessible to this employee.
        if document is None:
            continue

        content = document.markdown_content

        # Prevent excessively large documents from consuming
        # an unreasonable amount of LLM context.
        if len(content) > MAX_DOCUMENT_CHARS:
            content = (
                content[:MAX_DOCUMENT_CHARS]
                + "\n\n[Document truncated: maximum character limit reached.]"
            )

        search_results.append(
            {
                "document_id": document.document_id,
                "filename": document.original_filename,
                "content": content,
                "rrf_score": document_scores[document_id],
            }
        )

    return search_results
