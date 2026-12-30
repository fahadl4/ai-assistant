
from unittest.mock import AsyncMock, Mock

import pytest

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.rag.ingestion.ingest_document import ingest_document


def create_mock_db():
    db = Mock()

    db.add = Mock()
    db.add_all = Mock()

    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()

    return db


@pytest.fixture
def mock_embeddings(monkeypatch):
    async def fake_generate_embeddings(texts):
        return [[0.1] * 1536 for _ in texts]

    mock = AsyncMock(side_effect=fake_generate_embeddings)

    monkeypatch.setattr(
        "app.rag.ingestion.ingest_document.generate_embeddings",
        mock,
    )

    return mock


@pytest.mark.anyio
async def test_ingest_document(mock_embeddings):
    db = create_mock_db()

    result = await ingest_document(
        db=db,
        title="Employee Handbook",
        original_filename="handbook.md",
        markdown_content="# Employee Handbook\n\nCompany policies.",
        uploaded_by=1,
    )

    assert isinstance(result, Document)

    db.add.assert_called_once()
    db.add_all.assert_called_once()
    assert db.flush.await_count == 2

    # The upload service owns the transaction.
    db.commit.assert_not_awaited()

    mock_embeddings.assert_awaited_once()

    saved_chunks = db.add_all.call_args.args[0]

    assert len(saved_chunks) > 0

    for chunk in saved_chunks:
        assert isinstance(chunk, DocumentChunk)
        assert chunk.embedding is not None
        assert len(chunk.embedding) == 1536


@pytest.mark.anyio
async def test_ingest_document_rejects_empty_markdown():
    db = create_mock_db()

    with pytest.raises(ValueError):
        await ingest_document(
            db=db,
            title="Employee Handbook",
            original_filename="handbook.md",
            markdown_content="",
            uploaded_by=1,
        )

    db.add.assert_not_called()
    db.flush.assert_not_awaited()
    db.add_all.assert_not_called()
    db.commit.assert_not_awaited()
    db.rollback.assert_not_awaited()


@pytest.mark.anyio
async def test_ingest_document_raises_on_flush_failure(mock_embeddings):
    db = create_mock_db()
    db.flush.side_effect = Exception("Flush failed")

    with pytest.raises(Exception, match="Flush failed"):
        await ingest_document(
            db=db,
            title="Employee Handbook",
            original_filename="handbook.md",
            markdown_content="# Employee Handbook\n\nCompany policies.",
            uploaded_by=1,
        )

    db.rollback.assert_not_awaited()
    db.add_all.assert_not_called()
    db.commit.assert_not_awaited()

@pytest.mark.anyio
async def test_ingest_document_fails_when_embedding_generation_fails(
    mock_embeddings,
):
    db = create_mock_db()

    mock_embeddings.side_effect = Exception("OpenRouter API failed")

    with pytest.raises(Exception, match="OpenRouter API failed"):
        await ingest_document(
            db=db,
            title="Employee Handbook",
            original_filename="handbook.md",
            markdown_content="# Employee Handbook\n\nCompany policies.",
            uploaded_by=1,
        )

    db.add.assert_not_called()
    db.flush.assert_not_awaited()
    db.add_all.assert_not_called()
    db.commit.assert_not_awaited()
    db.rollback.assert_not_awaited()