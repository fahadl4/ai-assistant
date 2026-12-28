
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.rag.llm.answer_service import generate_rag_answer
from app.rag.retrieval.hybrid_search import hybrid_search
from app.schemas.rag import (
    RAGAskRequest,
    RAGAskResponse,
    RAGSearchRequest,
    RAGSearchResponse,
    RAGSearchResult,
)

router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


@router.post(
    "/search",
    response_model=RAGSearchResponse,
)
async def search_documents(
    request: RAGSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = await hybrid_search(
        db=db,
        query=request.query,
        user_id=current_user.user_id,
        is_super_admin=current_user.is_super_admin,
    )

    formatted_results = [
        RAGSearchResult(
            document_id=result["chunk"].document_id,
            chunk_id=result["chunk"].chunk_id,
            chunk_index=result["chunk"].chunk_index,
            filename=result["filename"],
            content=result["chunk"].content,
            word_count=result["chunk"].word_count,
            cosine_distance=result["cosine_distance"],
            cosine_similarity=result["cosine_similarity"],
            keyword_score=result["keyword_score"],
            rrf_score=result["rrf_score"],
        )
        for result in results
    ]

    return RAGSearchResponse(
        query=request.query,
        total_results=len(formatted_results),
        results=formatted_results,
    )

@router.post("/ask", response_model=RAGAskResponse)
async def ask_question(
    request: RAGAskRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await generate_rag_answer(
        db=db,
        question=request.question,
        user_id=current_user.user_id,
        is_super_admin=current_user.is_super_admin,
    )

    return RAGAskResponse(
        question=request.question,
        answer=result["answer"],
        sources=result["sources"],
    )