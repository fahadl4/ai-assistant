
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.vector_search import vector_search


@pytest.mark.anyio
async def test_vector_search_returns_chunks_with_scores_and_filename():
    # Create mock document chunks.
    chunk1 = MagicMock(spec=DocumentChunk)
    chunk2 = MagicMock(spec=DocumentChunk)

    # Simulate the rows returned by SQLAlchemy.
    # Each row contains:
    # (DocumentChunk, cosine_distance, cosine_similarity, filename)
    row1 = (chunk1, 0.10, 0.90, "employee_policy.md")
    row2 = (chunk2, 0.25, 0.75, "hr_guidelines.md")

    mock_result = MagicMock()
    mock_result.all.return_value = [row1, row2]

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    # Execute vector search.
    results = await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    # Verify that chunks, scores, and filenames are returned.
    assert len(results) == 2

    assert results[0]["chunk"] is chunk1
    assert results[0]["cosine_distance"] == 0.10
    assert results[0]["cosine_similarity"] == 0.90
    assert results[0]["filename"] == "employee_policy.md"

    assert results[1]["chunk"] is chunk2
    assert results[1]["cosine_distance"] == 0.25
    assert results[1]["cosine_similarity"] == 0.75
    assert results[1]["filename"] == "hr_guidelines.md"

    mock_db.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_vector_search_excludes_deleted_chunks_missing_embeddings_and_documents():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    statement = mock_db.execute.await_args.args[0]
    compiled_sql = str(
        statement.compile(compile_kwargs={"literal_binds": False})
    )

    assert "document_chunks.deleted_at IS NULL" in compiled_sql
    assert "document_chunks.embedding IS NOT NULL" in compiled_sql
    assert "documents.deleted_at IS NULL" in compiled_sql


@pytest.mark.anyio
async def test_vector_search_joins_documents():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    statement = mock_db.execute.await_args.args[0]
    compiled_sql = str(statement.compile())

    assert "JOIN documents" in compiled_sql


@pytest.mark.anyio
async def test_vector_search_applies_document_access_condition():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    statement = mock_db.execute.await_args.args[0]
    compiled_sql = str(
        statement.compile(compile_kwargs={"literal_binds": False})
    )

    # The document access condition uses correlated EXISTS subqueries.
    assert "EXISTS" in compiled_sql
    assert "document_permissions" in compiled_sql
    assert "user_permissions" in compiled_sql
    assert "permissions" in compiled_sql


@pytest.mark.anyio
async def test_vector_search_applies_custom_limit():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
        limit=10,
    )

    statement = mock_db.execute.await_args.args[0]

    assert statement._limit_clause.value == 10


@pytest.mark.anyio
async def test_vector_search_orders_by_cosine_distance():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    statement = mock_db.execute.await_args.args[0]
    compiled_sql = str(statement.compile())

    # pgvector uses the <=> operator for cosine distance.
    assert "embedding <=> " in compiled_sql

    # Results should be ordered by ascending distance.
    assert "DESC" not in compiled_sql
