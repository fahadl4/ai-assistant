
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

    # Validate and clean the incoming Markdown content.
    cleaned_markdown = load_markdown(markdown_content)

    # Split the Markdown into smaller chunks.
    chunks = chunk_markdown(cleaned_markdown, max_words=300)

    # Extract the text content from each chunk.
    chunk_texts = [chunk.content for chunk in chunks]

    # Generate one embedding vector for each chunk.
    embeddings = await generate_embeddings(chunk_texts)

    try:
        # Create the parent Document database record.
        document = Document(
            title=title,
            original_filename=original_filename,
            storage_path=storage_path,
            markdown_content=cleaned_markdown,
            uploaded_by=uploaded_by,
        )

        db.add(document)

        # Retrieve the generated document_id.
        await db.flush()

        # Prepare the child DocumentChunk records.
        db_chunks = []

        for chunk, embedding in zip(chunks, embeddings, strict=True):
            db_chunk = DocumentChunk(
                document=document,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                word_count=chunk.word_count,
                embedding=embedding,
            )

            db_chunks.append(db_chunk)

        # Add all chunks and embeddings.
        db.add_all(db_chunks)

        # Save everything in one transaction.
        await db.commit()

        return document

    except Exception:
        await db.rollback()
        raise
