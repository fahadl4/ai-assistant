
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.keyword_search import keyword_search


@pytest.mark.anyio
async def test_keyword_search_returns_chunks_with_scores_and_filename():
    # Create mock document chunks.
    chunk1 = MagicMock(spec=DocumentChunk)
    chunk2 = MagicMock(spec=DocumentChunk)

    # Simulate database rows:
    # (DocumentChunk, keyword_score, original_filename)
    row1 = (chunk1, 0.125, "employee_policy.md")
    row2 = (chunk2, 0.085, "hr_guidelines.md")

    mock_result = MagicMock()
    mock_result.all.return_value = [row1, row2]

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    # Execute keyword search.
    result = await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
    )

    # Verify that chunks, scores, and filenames are returned.
    assert len(result) == 2

    assert result[0]["chunk"] is chunk1
    assert result[0]["keyword_score"] == 0.125
    assert result[0]["filename"] == "employee_policy.md"

    assert result[1]["chunk"] is chunk2
    assert result[1]["keyword_score"] == 0.085
    assert result[1]["filename"] == "hr_guidelines.md"

    mock_db.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_keyword_search_uses_full_text_matching():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
    )

    stmt = mock_db.execute.await_args.args[0]
    sql = str(stmt)

    assert "@@" in sql
    assert "search_vector" in sql


@pytest.mark.anyio
async def test_keyword_search_excludes_deleted_chunks_and_documents():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
    )

    stmt = mock_db.execute.await_args.args[0]
    sql = str(stmt)

    assert "document_chunks.deleted_at IS NULL" in sql
    assert "documents.deleted_at IS NULL" in sql


@pytest.mark.anyio
async def test_keyword_search_joins_documents():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
    )

    stmt = mock_db.execute.await_args.args[0]
    sql = str(stmt)

    assert "JOIN documents" in sql


@pytest.mark.anyio
async def test_keyword_search_applies_document_access_condition():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
    )

    stmt = mock_db.execute.await_args.args[0]
    sql = str(stmt)

    # The document access condition uses correlated EXISTS subqueries.
    assert "EXISTS" in sql
    assert "document_permissions" in sql
    assert "user_permissions" in sql
    assert "permissions" in sql


@pytest.mark.anyio
async def test_keyword_search_orders_by_relevance():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
    )

    stmt = mock_db.execute.await_args.args[0]
    sql = str(stmt)

    assert "ts_rank" in sql
    assert "DESC" in sql


@pytest.mark.anyio
async def test_keyword_search_uses_custom_limit():
    mock_result = MagicMock()
    mock_result.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
        limit=10,
    )

    stmt = mock_db.execute.await_args.args[0]

    assert stmt._limit_clause.value == 10
