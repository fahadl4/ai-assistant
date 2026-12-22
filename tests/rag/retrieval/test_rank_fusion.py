
from unittest.mock import MagicMock

from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.rank_fusion import reciprocal_rank_fusion


def create_search_result(
    chunk_id: int,
    filename: str,
    cosine_distance: float | None = None,
    cosine_similarity: float | None = None,
    keyword_score: float | None = None,
) -> dict:
    """Create a mock search result with its metadata."""

    chunk = MagicMock(spec=DocumentChunk)
    chunk.chunk_id = chunk_id

    return {
        "chunk": chunk,
        "filename": filename,
        "cosine_distance": cosine_distance,
        "cosine_similarity": cosine_similarity,
        "keyword_score": keyword_score,
    }


def test_reciprocal_rank_fusion_combines_overlapping_chunks():
    # Chunk A appears in both searches.
    # Chunk B appears only in vector search.
    vector_results = [
        create_search_result(1, "employee_policy.md", 0.10, 0.90),
        create_search_result(2, "hr_guidelines.md", 0.25, 0.75),
    ]

    keyword_results = [
        create_search_result(
            1,
            "employee_policy.md",
            keyword_score=0.125,
        )
    ]

    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results,
    )

    # Chunk A receives contributions from both searches.
    assert results[0]["chunk"].chunk_id == 1
    assert results[1]["chunk"].chunk_id == 2

    # Both chunks should appear only once.
    assert len(results) == 2


def test_reciprocal_rank_fusion_sorts_by_highest_score():
    vector_results = [
        create_search_result(1, "policy_a.md", 0.10, 0.90),
        create_search_result(2, "policy_b.md", 0.20, 0.80),
    ]

    keyword_results = [
        create_search_result(3, "policy_c.md", keyword_score=0.15),
        create_search_result(2, "policy_b.md", keyword_score=0.20),
    ]

    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results,
    )

    # Chunk 2 appears in both searches and ranks first.
    result_ids = [
        result["chunk"].chunk_id
        for result in results
    ]

    assert result_ids == [2, 1, 3]


def test_reciprocal_rank_fusion_includes_unique_chunks():
    vector_results = [
        create_search_result(1, "policy_a.md", 0.10, 0.90),
        create_search_result(2, "policy_b.md", 0.20, 0.80),
    ]

    keyword_results = [
        create_search_result(3, "policy_c.md", keyword_score=0.15),
    ]

    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results,
    )

    result_ids = {
        result["chunk"].chunk_id
        for result in results
    }

    assert result_ids == {1, 2, 3}
    assert len(results) == 3


def test_reciprocal_rank_fusion_preserves_search_scores_and_filename():
    vector_results = [
        create_search_result(
            chunk_id=1,
            filename="employee_policy.md",
            cosine_distance=0.10,
            cosine_similarity=0.90,
        )
    ]

    keyword_results = [
        create_search_result(
            chunk_id=1,
            filename="employee_policy.md",
            keyword_score=0.125,
        )
    ]

    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results,
    )

    result = results[0]

    assert result["filename"] == "employee_policy.md"
    assert result["cosine_distance"] == 0.10
    assert result["cosine_similarity"] == 0.90
    assert result["keyword_score"] == 0.125
    assert result["rrf_score"] > 0


def test_reciprocal_rank_fusion_handles_vector_only_results():
    vector_results = [
        create_search_result(1, "employee_policy.md", 0.10, 0.90),
    ]

    results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=[],
    )

    assert len(results) == 1
    assert results[0]["chunk"].chunk_id == 1
    assert results[0]["cosine_similarity"] == 0.90
    assert results[0]["keyword_score"] is None


def test_reciprocal_rank_fusion_handles_keyword_only_results():
    keyword_results = [
        create_search_result(
            1,
            "employee_policy.md",
            keyword_score=0.125,
        ),
    ]

    results = reciprocal_rank_fusion(
        vector_results=[],
        keyword_results=keyword_results,
    )

    assert len(results) == 1
    assert results[0]["chunk"].chunk_id == 1
    assert results[0]["cosine_similarity"] is None
    assert results[0]["keyword_score"] == 0.125


def test_reciprocal_rank_fusion_handles_empty_results():
    results = reciprocal_rank_fusion(
        vector_results=[],
        keyword_results=[],
    )

    assert results == []
