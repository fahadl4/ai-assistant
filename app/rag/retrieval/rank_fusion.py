
from app.models.document_chunk import DocumentChunk


def reciprocal_rank_fusion(
    vector_results: list[DocumentChunk],
    keyword_results: list[DocumentChunk],
    k: int = 60,
) -> list[DocumentChunk]:
    # Store the combined RRF score for each unique chunk ID.
    scores = {}

    # Store the actual DocumentChunk objects so we can return them later.
    # We use chunk IDs as dictionary keys to retrieve chunks efficiently.
    chunks_by_id = {}

    # Process vector search results.
    # enumerate() assigns ranks starting from 1 because RRF uses 1-based ranks.
    for rank, chunk in enumerate(vector_results, start=1):

        # Calculate the vector search contribution to this chunk's RRF score.
        # Higher-ranked results receive higher scores.
        scores[chunk.chunk_id] = 1 / (k + rank)

        # Save the actual chunk object using its unique ID.
        chunks_by_id[chunk.chunk_id] = chunk

    # Process keyword search results.
    for rank, chunk in enumerate(keyword_results, start=1):

        # Add the keyword search contribution to the existing RRF score.
        # If this chunk was not found in vector results, start its score at 0.
        # This combines scores when the same chunk appears in both searches.
        scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0) + (
            1 / (k + rank)
        )

        # Save the actual chunk object for later retrieval.
        chunks_by_id[chunk.chunk_id] = chunk

    # Sort chunk IDs by their combined RRF scores.
    # reverse=True places the highest-scoring chunks first.
    ranked_chunk_ids = sorted(
        scores,
        key=scores.get,
        reverse=True,
    )

    # Return the actual DocumentChunk objects in descending RRF score order.
    return [
        chunks_by_id[chunk_id]
        for chunk_id in ranked_chunk_ids
    ]
