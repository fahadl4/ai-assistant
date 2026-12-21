
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.keyword_search import keyword_search


@pytest.mark.anyio
async def test_keyword_search_returns_matching_chunks():
    chunk1 = MagicMock(spec=DocumentChunk)
    chunk2 = MagicMock(spec=DocumentChunk)

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [chunk1, chunk2]

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await keyword_search(
        db=mock_db,
        query="company documents",
        user_id=2,
    )

    assert result == [chunk1, chunk2]
    mock_db.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_keyword_search_uses_full_text_matching():
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []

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
    mock_result.scalars.return_value.all.return_value = []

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
    mock_result.scalars.return_value.all.return_value = []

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
    mock_result.scalars.return_value.all.return_value = []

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
    mock_result.scalars.return_value.all.return_value = []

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
    mock_result.scalars.return_value.all.return_value = []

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
