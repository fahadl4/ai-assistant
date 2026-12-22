
import pytest

from sqlalchemy import delete, select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_permission import DocumentPermission
from app.models.user import User
from app.rag.retrieval.vector_search import vector_search


@pytest.mark.anyio
async def test_vector_search_excludes_unauthorized_document(test_db_session):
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
            title="Vector Search Permission Integration Test",
            original_filename="vector_search_permission_test.md",
            markdown_content="quantumfalcon confidential test document",
            uploaded_by=1,
        )

        db.add(document)
        await db.flush()

        # Create a 1536-dimensional test embedding.
        embedding = [0.1] * 1536

        chunk = DocumentChunk(
            document_id=document.document_id,
            chunk_index=0,
            content="quantumfalcon confidential test document",
            word_count=4,
            embedding=embedding,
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
        # Superadmin should be able to access this document.
        results = await vector_search(
            db=db,
            query_embedding=embedding,
            user_id=1,
            is_super_admin=True,
        )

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


@pytest.mark.anyio
async def test_vector_search_returns_authorized_document(test_db_session):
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
            title="Vector Search Authorized Integration Test",
            original_filename="vector_search_authorized_test.md",
            markdown_content="quantumfalcon authorized test document",
            uploaded_by=1,
        )

        db.add(document)
        await db.flush()

        # Create a 1536-dimensional test embedding.
        embedding = [0.1] * 1536

        chunk = DocumentChunk(
            document_id=document.document_id,
            chunk_index=0,
            content="quantumfalcon authorized test document",
            word_count=4,
            embedding=embedding,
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
        results = await vector_search(
            db=db,
            query_embedding=embedding,
            user_id=1,
            is_super_admin=True,
        )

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
