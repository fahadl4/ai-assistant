
from pathlib import Path
from uuid import uuid4

import pytest

from sqlalchemy import delete, select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_permission import DocumentPermission
from app.models.user_permission import UserPermission
from app.services.document_service import ingest_document
from app.rag.retrieval.hybrid_search import hybrid_search


@pytest.mark.anyio
async def test_ingestion_and_hybrid_search_integration(test_db_session):
    db = test_db_session

    user_id = 2
    permission_id = 1

    document_id = None

    markdown_file = (
        Path(__file__).resolve().parents[2]
        / "fixtures"
        / "sample_large_policy.md"
    )

    assert markdown_file.exists(), "Sample Markdown file was not found."

    markdown_content = markdown_file.read_text(encoding="utf-8")
    test_filename = f"test_{uuid4().hex}_large_policy.md"

    try:
        # Step 1: Verify that the test user already has
        # the required general-document permission.
        permission_result = await db.execute(
            select(UserPermission).where(
                UserPermission.user_id == user_id,
                UserPermission.permission_id == permission_id,
                UserPermission.is_enabled.is_(True),
                UserPermission.deleted_at.is_(None),
            )
        )

        assert permission_result.scalar_one_or_none() is not None, (
            "Integration test user does not have "
            "view_general_docs permission."
        )

        # Step 2: Ingest the Markdown document.
        document = await ingest_document(
            db=db,
            title="Hybrid Search Integration Test",
            original_filename=test_filename,
            markdown_content=markdown_content,
            uploaded_by=user_id,
        )

        # Save the ID separately for reliable cleanup.
        document_id = document.document_id

        # Step 3: Verify that ingestion saved two chunks.
        chunk_result = await db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
        )

        chunks = chunk_result.scalars().all()

        assert len(chunks) == 2
        assert [chunk.chunk_index for chunk in chunks] == [0, 1]

        for chunk in chunks:
            assert chunk.embedding is not None
            assert len(chunk.embedding) == 1536

        # Step 4: Assign the required permission to the document.
        document_permission = DocumentPermission(
            document_id=document_id,
            permission_id=permission_id,
        )

        db.add(document_permission)
        await db.commit()

        # Step 5: Search using a natural-language question.
        results = await hybrid_search(
            db=db,
            query="How many annual leave days do full-time employees receive?",
            user_id=user_id,
            limit=5,
        )

        # Step 6: Verify that hybrid search returned results.
        assert results, "Hybrid search returned no results."

        # Verify that the expected information from our
        # newly ingested document was retrieved.
        assert any(
            result.document_id == document_id
            and "20 working days" in result.content
            for result in results
        ), "The expected chunk from the test document was not retrieved."

    finally:
        # Roll back any unfinished transaction.
        await db.rollback()

        # Clean up only this test's temporary document.
        if document_id is not None:
            await db.execute(
                delete(DocumentPermission).where(
                    DocumentPermission.document_id == document_id
                )
            )

            await db.execute(
                delete(DocumentChunk).where(
                    DocumentChunk.document_id == document_id
                )
            )

            await db.execute(
                delete(Document).where(
                    Document.document_id == document_id
                )
            )

            await db.commit()
