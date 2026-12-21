
import pytest

from sqlalchemy import delete

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_permission import DocumentPermission
from app.models.user_permission import UserPermission
from app.rag.retrieval.keyword_search import keyword_search


@pytest.mark.anyio
async def test_keyword_search_finds_matching_chunk(test_db_session):
    document = None
    user_permission = None

    try:
        # Create a temporary document.
        document = Document(
            title="Keyword Search Integration Test",
            original_filename="keyword_search_test.md",
            markdown_content="quantumfalcon employee handbook",
            uploaded_by=2,
        )

        test_db_session.add(document)
        await test_db_session.flush()

        # Create a chunk.
        chunk = DocumentChunk(
            document_id=document.document_id,
            chunk_index=0,
            content="quantumfalcon employee handbook",
            word_count=3,
        )

        test_db_session.add(chunk)

        # Require view_general_docs permission.
        document_permission = DocumentPermission(
            document_id=document.document_id,
            permission_id=1,
        )

        test_db_session.add(document_permission)

        # Give user 2 the required permission.
        user_permission = UserPermission(
            user_id=2,
            permission_id=1,
            is_enabled=True,
        )

        test_db_session.add(user_permission)
        await test_db_session.flush()

        # Search as user 2.
        results = await keyword_search(
            db=test_db_session,
            query="quantumfalcon employee handbook",
            user_id=2,
        )

        # The matching chunk should be returned.
        result_chunk_ids = {result.chunk_id for result in results}

        assert chunk.chunk_id in result_chunk_ids

    except Exception:
        await test_db_session.rollback()
        raise

    finally:
        if document is not None and document.document_id is not None:
            await test_db_session.rollback()

            # Remove the permission assignment created by this test.
            if user_permission is not None:
                await test_db_session.execute(
                    delete(UserPermission).where(
                        UserPermission.user_id == user_permission.user_id,
                        UserPermission.permission_id == user_permission.permission_id,
                    )
                )

            await test_db_session.execute(
                delete(DocumentPermission).where(
                    DocumentPermission.document_id == document.document_id
                )
            )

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


@pytest.mark.anyio
async def test_keyword_search_excludes_unauthorized_document(test_db_session):
    document = None

    try:
        # Create a temporary document.
        document = Document(
            title="Keyword Search Unauthorized Integration Test",
            original_filename="keyword_search_unauthorized_test.md",
            markdown_content="quantumfalcon confidential handbook",
            uploaded_by=2,
        )

        test_db_session.add(document)
        await test_db_session.flush()

        # Create a chunk.
        chunk = DocumentChunk(
            document_id=document.document_id,
            chunk_index=0,
            content="quantumfalcon confidential handbook",
            word_count=3,
        )

        test_db_session.add(chunk)

        # Require view_general_docs permission.
        document_permission = DocumentPermission(
            document_id=document.document_id,
            permission_id=1,
        )

        test_db_session.add(document_permission)
        await test_db_session.flush()

        # Search as user 2, who has no permission assignment.
        results = await keyword_search(
            db=test_db_session,
            query="quantumfalcon confidential handbook",
            user_id=2,
        )

        # The unauthorized chunk must not be returned.
        result_chunk_ids = {result.chunk_id for result in results}

        assert chunk.chunk_id not in result_chunk_ids

    except Exception:
        await test_db_session.rollback()
        raise

    finally:
        if document is not None and document.document_id is not None:
            await test_db_session.rollback()

            await test_db_session.execute(
                delete(DocumentPermission).where(
                    DocumentPermission.document_id == document.document_id
                )
            )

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
