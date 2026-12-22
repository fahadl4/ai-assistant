
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.rag.ingestion import ingest_document


@pytest.mark.anyio
async def test_document_ingestion_with_real_embeddings(test_db_session):
    document = None

    try:
        # Find our dedicated integration-test user.
        result = await test_db_session.execute(
            select(User).where(
                User.user_email == "rag-integration-test@company.invalid",
                User.deleted_at.is_(None),
            )
        )
        test_user = result.scalar_one()

        # Create a document with a unique title.
        unique_id = uuid4().hex[:8]

        document = await ingest_document.ingest_document(
            db=test_db_session,
            title=f"Integration Test {unique_id}",
            original_filename="integration_test.md",
            markdown_content=(
                "# Integration Test\n\n"
                "This document tests real embedding generation "
                "and PostgreSQL vector storage."
            ),
            uploaded_by=test_user.user_id,
        )

        # Retrieve the chunks from PostgreSQL.
        result = await test_db_session.execute(
            select(DocumentChunk).where(
                DocumentChunk.document_id == document.document_id
            )
        )
        saved_chunks = result.scalars().all()

        # Verify that chunks were saved.
        assert len(saved_chunks) > 0

        # Verify that real embeddings were stored.
        for chunk in saved_chunks:
            assert chunk.embedding is not None
            assert len(chunk.embedding) == 4096

        print(f"Document ID: {document.document_id}")
        print(f"Saved chunks: {len(saved_chunks)}")
        print("Real embeddings successfully stored.")

    finally:
        # Clean up only this test's document and chunks.
        if document is not None:
            await test_db_session.execute(
                delete(DocumentChunk).where(
                    DocumentChunk.document_id == document.document_id
                )
            )

            await test_db_session.execute(
                delete(Document).where(
                    Document.document_id == document.document_id
                )
            )

            await test_db_session.commit()
