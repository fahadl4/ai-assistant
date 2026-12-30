
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.rag.chunking.markdown_chunker import chunk_markdown
from app.rag.embeddings.embedding_service import generate_embeddings
from app.rag.ingestion.markdown_loader import load_markdown


async def ingest_document(
    db: AsyncSession,
    title: str,
    original_filename: str,
    markdown_content: str,
    uploaded_by: int,
    storage_path: str | None = None,
) -> Document:
    """
    Prepare a Markdown document for ingestion.

    This function:
    1. Validates and cleans Markdown.
    2. Splits Markdown into chunks.
    3. Generates embeddings.
    4. Creates the Document record.
    5. Creates associated DocumentChunk records.
    6. Flushes changes without committing.

    The calling service is responsible for committing or
    rolling back the complete transaction.
    """

    # Step 1: Validate and clean Markdown.
    cleaned_markdown = load_markdown(markdown_content)

    # Step 2: Split Markdown into chunks.
    chunks = chunk_markdown(
        cleaned_markdown,
        max_words=300,
    )

    # Step 3: Extract chunk text.
    chunk_texts = [
        chunk.content
        for chunk in chunks
    ]

    # Step 4: Generate embeddings.
    embeddings = await generate_embeddings(chunk_texts)

    # Step 5: Create the Document record.
    document = Document(
        title=title,
        original_filename=original_filename,
        storage_path=storage_path,
        markdown_content=cleaned_markdown,
        uploaded_by=uploaded_by,
    )

    db.add(document)

    # Generate document_id without committing.
    await db.flush()

    # Step 6: Create DocumentChunk records.
    db_chunks = []

    for chunk, embedding in zip(
        chunks,
        embeddings,
        strict=True,
    ):
        db_chunk = DocumentChunk(
            document=document,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            word_count=chunk.word_count,
            embedding=embedding,
        )

        db_chunks.append(db_chunk)

    # Step 7: Add chunks to the current transaction.
    db.add_all(db_chunks)

    # Flush changes without committing.
    await db.flush()

    return document
