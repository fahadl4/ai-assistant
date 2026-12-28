from pydantic import BaseModel, Field


class RAGSearchRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=2000,
        description="The employee's question.",
    )


class RAGSearchResult(BaseModel):
    document_id: int
    chunk_id: int
    chunk_index: int
    filename: str
    content: str
    word_count: int

    cosine_distance: float | None = None
    cosine_similarity: float | None = None
    keyword_score: float | None = None
    rrf_score: float


class RAGSearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[RAGSearchResult]


class RAGAskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
        description="The employee's question.",
    )


class RAGAskResponse(BaseModel):
    question: str
    answer: str
    sources: list[str]
