
from unittest.mock import MagicMock

from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.rank_fusion import reciprocal_rank_fusion


def test_reciprocal_rank_fusion_combines_overlapping_chunks():
    # Arrange: create two mock chunks with unique IDs.
    chunk_a = MagicMock(spec=DocumentChunk)
    chunk_a.chunk_id = 1

    chunk_b = MagicMock(spec=DocumentChunk)
    chunk_b.chunk_id = 2

    # Chunk A ranks first in both searches.
    # Chunk B appears only in vector search.
    vector_results = [chunk_a, chunk_b]
    keyword_results = [chunk_a]

    # Act: combine the two search rankings.
    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results,
    )

    # Assert: Chunk A ranks first because it receives scores
    # from both vector search and keyword search.
    assert results[0].chunk_id == 1
    assert results[1].chunk_id == 2

    # Both chunks should appear only once.
    assert len(results) == 2


def test_reciprocal_rank_fusion_sorts_by_highest_score():
    chunk_a = MagicMock(spec=DocumentChunk)
    chunk_a.chunk_id = 1

    chunk_b = MagicMock(spec=DocumentChunk)
    chunk_b.chunk_id = 2

    chunk_c = MagicMock(spec=DocumentChunk)
    chunk_c.chunk_id = 3

    # Different rankings in the two search methods.
    vector_results = [chunk_a, chunk_b]
    keyword_results = [chunk_c, chunk_b]

    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results,
    )

    # Chunk B receives a score from both searches.
    # It should rank above A and C.
    assert [chunk.chunk_id for chunk in results] == [2, 1, 3]


def test_reciprocal_rank_fusion_includes_unique_chunks():
    chunk_a = MagicMock(spec=DocumentChunk)
    chunk_a.chunk_id = 1

    chunk_b = MagicMock(spec=DocumentChunk)
    chunk_b.chunk_id = 2

    chunk_c = MagicMock(spec=DocumentChunk)
    chunk_c.chunk_id = 3

    vector_results = [chunk_a, chunk_b]
    keyword_results = [chunk_c]

    results = reciprocal_rank_fusion(
        vector_results,
        keyword_results,
    )

    result_ids = {chunk.chunk_id for chunk in results}

    assert result_ids == {1, 2, 3}
    assert len(results) == 3


def test_reciprocal_rank_fusion_handles_empty_results():
    results = reciprocal_rank_fusion(
        vector_results=[],
        keyword_results=[],
    )

    assert results == []
