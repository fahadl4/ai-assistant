
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.vector_search import vector_search


@pytest.mark.anyio
async def test_vector_search_returns_chunks():
    chunk1 = MagicMock(spec=DocumentChunk)
    chunk2 = MagicMock(spec=DocumentChunk)

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [chunk1, chunk2]

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    assert result == [chunk1, chunk2]
    mock_db.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_vector_search_excludes_deleted_chunks_missing_embeddings_and_documents():
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    statement = mock_db.execute.await_args.args[0]
    compiled_sql = str(statement.compile(compile_kwargs={"literal_binds": False}))

    assert "document_chunks.deleted_at IS NULL" in compiled_sql
    assert "document_chunks.embedding IS NOT NULL" in compiled_sql
    assert "documents.deleted_at IS NULL" in compiled_sql


@pytest.mark.anyio
async def test_vector_search_joins_documents():
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []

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
    mock_result.scalars.return_value.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    statement = mock_db.execute.await_args.args[0]
    compiled_sql = str(statement.compile(compile_kwargs={"literal_binds": False}))

    # The document access condition uses correlated EXISTS subqueries.
    assert "EXISTS" in compiled_sql
    assert "document_permissions" in compiled_sql
    assert "user_permissions" in compiled_sql
    assert "permissions" in compiled_sql


@pytest.mark.anyio
async def test_vector_search_applies_custom_limit():
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []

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
    mock_result.scalars.return_value.all.return_value = []

    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    await vector_search(
        db=mock_db,
        query_embedding=[0.1, 0.2, 0.3],
        user_id=2,
    )

    statement = mock_db.execute.await_args.args[0]
    compiled_sql = str(statement.compile())

    assert "embedding <=> " in compiled_sql
    assert "DESC" not in compiled_sql
