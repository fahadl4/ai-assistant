from app.schemas.chunk import Chunk


def split_paragraphs(markdown: str) -> list[str]:
    # Split Markdown into paragraphs using blank lines.
    # Remove extra whitespace and ignore empty paragraphs.
    return [
        para.strip()
        for para in markdown.split("\n\n")
        if para.strip()
    ]


def count_words(text: str) -> int:
    # Split the text into words and return the total word count.
    return len(text.split())


def group_paragraphs(paragraphs: list[str], max_words: int) -> list[str]:
    # Store the completed chunks.
    chunks = []

    # Store paragraphs that are currently being grouped.
    current_chunk = ""

    for paragraph in paragraphs:
        # Count the words in the current paragraph.
        word_count = count_words(paragraph)

        # Handle paragraphs that individually exceed the maximum word count.
        if word_count > max_words:

            # Save the existing chunk before handling the oversized paragraph.
            if current_chunk.split():
                chunks.append(current_chunk)
                current_chunk = ""

            # Keep the oversized paragraph as its own chunk.
            chunks.append(paragraph)

            # Move to the next paragraph.
            continue

        # If there is no current chunk, start one with this paragraph.
        if not current_chunk.split():
            current_chunk = paragraph

        else:
            # Combine the current chunk with the new paragraph.
            combined_chunk = current_chunk + "\n\n" + paragraph

            # Count the words in the combined chunk.
            combined_word_count = count_words(combined_chunk)

            # If the combined chunk fits within the limit, update it.
            if combined_word_count <= max_words:
                current_chunk = combined_chunk

            else:
                # Save the existing chunk because the new paragraph doesn't fit.
                chunks.append(current_chunk)

                # Start a new chunk with the paragraph that didn't fit.
                current_chunk = paragraph

    # Save the remaining chunk after the loop finishes.
    if current_chunk.split():
        chunks.append(current_chunk)

    # Return all completed chunks.
    return chunks

def chunk_markdown(markdown: str, max_words: int) -> list[Chunk]:
    # Split the Markdown content into individual paragraphs.
    paragraphs = split_paragraphs(markdown)

    # Group paragraphs together according to the maximum word limit.
    grouped_chunks = group_paragraphs(paragraphs, max_words)

    # Store the final Chunk objects.
    chunks = []

    # Loop through the grouped text and assign an index to each chunk.
    for index, content in enumerate(grouped_chunks):

        # Create a Chunk object containing the text, index, and word count.
        chunk = Chunk(
            content=content,
            chunk_index=index,
            word_count=count_words(content)
        )

        # Add the newly created Chunk object to the list.
        chunks.append(chunk)

    # Return all generated Chunk objects.
    return chunks 