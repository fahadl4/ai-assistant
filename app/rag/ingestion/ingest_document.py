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
    Ingest a document into the database.

    This function:
    1. Validates and cleans the Markdown content.
    2. Splits the Markdown into smaller chunks.
    3. Generates an embedding for each chunk.
    4. Creates a Document record.
    5. Creates DocumentChunk records linked to that document.
    6. Saves the document and all its chunks in one transaction.

    Args:
        db: The active asynchronous database session.
        title: The document's title.
        original_filename: The name of the originally uploaded file.
        markdown_content: The normalized Markdown content.
        uploaded_by: ID of the user who uploaded the document.
        storage_path: Relative path to the preserved original file.

    Returns:
        The newly created Document database object.
    """

    # Step 1: Validate and clean the incoming Markdown.
    # This ensures that the content is valid and not empty.
    cleaned_markdown = load_markdown(markdown_content)

    # Step 2: Split the Markdown into smaller chunks.
    # Each chunk contains up to 300 words, based on our current chunking strategy.
    chunks = chunk_markdown(cleaned_markdown, max_words=300)

    # Step 3: Extract only the text from each chunk.
    # The embedding model needs text, not the complete Chunk objects.
    chunk_texts = [chunk.content for chunk in chunks]

    # Step 4: Generate an embedding vector for every chunk.
    # The returned list contains one embedding per input text,
    # in the same order as the input chunks.
    embeddings = await generate_embeddings(chunk_texts)

    try:
        # Step 5: Create the parent Document database record.
        # This stores the document's metadata and complete Markdown content.
        document = Document(
            title=title,
            original_filename=original_filename,
            storage_path=storage_path,
            markdown_content=cleaned_markdown,
            uploaded_by=uploaded_by,
        )

        # Add the document to the current database session.
        # It is not permanently saved yet.
        db.add(document)

        # Flush sends pending changes to PostgreSQL without committing.
        # This allows PostgreSQL to generate the document_id.
        # We need that ID to associate the chunks with their parent document.
        await db.flush()

        # Step 6: Prepare the child DocumentChunk records.
        db_chunks = []

        # Pair each chunk with its corresponding embedding.
        # strict=True raises an error if the two lists have different lengths.
        for chunk, embedding in zip(chunks, embeddings, strict=True):

            # Create a database record for this individual chunk.
            db_chunk = DocumentChunk(
                document=document,          # Links the chunk to its parent document.
                chunk_index=chunk.chunk_index,  # Preserves the chunk's position.
                content=chunk.content,      # Stores the actual chunk text.
                word_count=chunk.word_count,  # Stores the number of words.
                embedding=embedding,        # Stores the generated vector.
            )

            # Keep the chunk record in a list before adding it to the session.
            db_chunks.append(db_chunk)

        # Step 7: Add all chunk records to the database session.
        db.add_all(db_chunks)

        # Step 8: Commit everything in one transaction.
        # Both the Document and its DocumentChunk records are saved together.
        await db.commit()

        # Return the newly created document.
        return document

    except Exception:
        # If a database operation fails, undo all pending database changes.
        # This prevents saving a document without its associated chunks.
        await db.rollback()

        # Pass the original error to the caller so it can be handled there.
        raise