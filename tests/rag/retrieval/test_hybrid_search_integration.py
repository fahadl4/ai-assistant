
from pathlib import Path
from uuid import uuid4

import pytest

from sqlalchemy import delete, select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_permission import DocumentPermission
from app.rag.ingestion.ingest_document import ingest_document
from app.rag.retrieval.hybrid_search import hybrid_search


@pytest.mark.anyio
async def test_ingestion_and_hybrid_search_integration(test_db_session):
    db = test_db_session

    user_id = 1  # Existing superadmin user.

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
        # Step 1: Verify that the superadmin exists.
        from app.models.user import User

        user_result = await db.execute(
            select(User).where(
                User.user_id == user_id,
                User.is_super_admin.is_(True),
            )
        )

        assert user_result.scalar_one_or_none() is not None, (
            "Superadmin user was not found."
        )

        # Step 2: Ingest the Markdown document.
        document = await ingest_document(
            db=db,
            title="Hybrid Search Integration Test",
            original_filename=test_filename,
            markdown_content=markdown_content,
            uploaded_by=user_id,
        )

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

        # Step 4: Search as superadmin.
        # Superadmin can access documents without assigned permissions.
        results = await hybrid_search(
            db=db,
            query="How many annual leave days do full-time employees receive?",
            user_id=user_id,
            is_super_admin=True,
            limit=5,
        )

        # Step 5: Verify that hybrid search returned results.
        assert results, "Hybrid search returned no results."

        matching_results = [
            result
            for result in results
            if (
                result["chunk"].document_id == document_id
                and "20 working days" in result["chunk"].content
            )
        ]

        assert matching_results, (
            "The expected chunk from the test document was not retrieved."
        )

        # Step 6: Verify result metadata.
        matching_result = matching_results[0]

        assert matching_result["filename"] == test_filename
        assert matching_result["rrf_score"] > 0
        assert matching_result["chunk"] is not None

    finally:
        await db.rollback()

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
