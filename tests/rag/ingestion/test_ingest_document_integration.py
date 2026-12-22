
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.rag.ingestion.ingest_document import ingest_document


@pytest.mark.anyio
async def test_ingest_large_markdown_document(test_db_session):
    db = test_db_session

    markdown_file = (
        Path(__file__).resolve().parents[2]
        / "fixtures"
        / "sample_large_policy.md"
    )

    assert markdown_file.exists(), "Sample Markdown file was not found."

    markdown_content = markdown_file.read_text(encoding="utf-8")
    test_filename = f"test_{uuid4().hex}_sample_large_policy.md"

    document = None

    try:
        document = await ingest_document(
            db=db,
            title="Test Large Employee Policy",
            original_filename=test_filename,
            markdown_content=markdown_content,
            uploaded_by=2,
        )

        assert document.document_id is not None
        assert document.original_filename == test_filename

        result = await db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.document_id)
            .order_by(DocumentChunk.chunk_index)
        )

        chunks = result.scalars().all()

        # Verify that two chunks were saved.
        assert len(chunks) == 2

        # Verify sequential chunk indexes.
        assert [chunk.chunk_index for chunk in chunks] == [0, 1]

        # Verify every chunk has content and a valid word count.
        for chunk in chunks:
            assert chunk.content
            assert chunk.word_count > 0
            assert chunk.word_count <= 300

            # Verify each chunk has its own embedding.
            assert chunk.embedding is not None
            assert len(chunk.embedding) == 1536

    finally:
        if document is not None:
            await db.execute(
                delete(DocumentChunk).where(
                    DocumentChunk.document_id == document.document_id
                )
            )

            await db.execute(
                delete(Document).where(
                    Document.document_id == document.document_id
                )
            )

            await db.commit()
