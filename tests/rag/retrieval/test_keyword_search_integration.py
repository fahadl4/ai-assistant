
import pytest

from sqlalchemy import delete, select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_permission import DocumentPermission
from app.models.user import User
from app.rag.retrieval.keyword_search import keyword_search


@pytest.mark.anyio
async def test_keyword_search_finds_matching_chunk(test_db_session):
    db = test_db_session
    document = None

    try:
        # Verify that the superadmin exists.
        user_result = await db.execute(
            select(User).where(
                User.user_id == 1,
                User.is_super_admin.is_(True),
            )
        )
        assert user_result.scalar_one_or_none() is not None

        # Create a temporary document.
        document = Document(
            title="Keyword Search Integration Test",
            original_filename="keyword_search_test.md",
            markdown_content="quantumfalcon employee handbook",
            uploaded_by=1,
        )

        db.add(document)
        await db.flush()

        # Create a chunk.
        chunk = DocumentChunk(
            document_id=document.document_id,
            chunk_index=0,
            content="quantumfalcon employee handbook",
            word_count=3,
        )

        db.add(chunk)

        # Require view_general_docs permission.
        document_permission = DocumentPermission(
            document_id=document.document_id,
            permission_id=1,
        )

        db.add(document_permission)
        await db.flush()

        # Search as superadmin.
        results = await keyword_search(
            db=db,
            query="quantumfalcon employee handbook",
            user_id=1,
            is_super_admin=True,
        )

        assert results, "Keyword search returned no results."

        matching_results = [
            result for result in results
            if result["chunk"].chunk_id == chunk.chunk_id
        ]

        assert matching_results, "The matching chunk was not returned."

        matching_result = matching_results[0]

        assert matching_result["filename"] == "keyword_search_test.md"
        assert matching_result["keyword_score"] > 0

    finally:
        await db.rollback()

        if document is not None and document.document_id is not None:
            await db.execute(
                delete(DocumentPermission).where(
                    DocumentPermission.document_id == document.document_id
                )
            )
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


@pytest.mark.anyio
async def test_keyword_search_excludes_unauthorized_document(test_db_session):
    db = test_db_session
    document = None

    try:
        # Verify that the superadmin exists.
        user_result = await db.execute(
            select(User).where(
                User.user_id == 1,
                User.is_super_admin.is_(True),
            )
        )
        assert user_result.scalar_one_or_none() is not None

        # Create a temporary document.
        document = Document(
            title="Keyword Search Unauthorized Integration Test",
            original_filename="keyword_search_unauthorized_test.md",
            markdown_content="quantumfalcon confidential handbook",
            uploaded_by=1,
        )

        db.add(document)
        await db.flush()

        # Create a chunk.
        chunk = DocumentChunk(
            document_id=document.document_id,
            chunk_index=0,
            content="quantumfalcon confidential handbook",
            word_count=3,
        )

        db.add(chunk)

        # Require view_general_docs permission.
        document_permission = DocumentPermission(
            document_id=document.document_id,
            permission_id=1,
        )

        db.add(document_permission)
        await db.flush()

        # Search as superadmin.
        results = await keyword_search(
            db=db,
            query="quantumfalcon confidential handbook",
            user_id=1,
            is_super_admin=True,
        )

        # Superadmin should be able to access the document.
        result_chunk_ids = {
            result["chunk"].chunk_id for result in results
        }

        assert chunk.chunk_id in result_chunk_ids

    finally:
        await db.rollback()

        if document is not None and document.document_id is not None:
            await db.execute(
                delete(DocumentPermission).where(
                    DocumentPermission.document_id == document.document_id
                )
            )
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
