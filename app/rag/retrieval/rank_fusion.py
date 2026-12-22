
def reciprocal_rank_fusion(
    vector_results: list[dict],
    keyword_results: list[dict],
    k: int = 60,
) -> list[dict]:
    """
    Combine vector search and keyword search results using
    Reciprocal Rank Fusion (RRF).

    Returns:
        A list of dictionaries containing:
        - chunk: DocumentChunk object.
        - filename: Original document filename.
        - cosine_distance: Vector search distance, if available.
        - cosine_similarity: Vector similarity, if available.
        - keyword_score: Keyword relevance score, if available.
        - rrf_score: Combined RRF score.
    """

    # Store the combined RRF score for each unique chunk ID.
    scores = {}

    # Store the chunk and its search metadata.
    results_by_id = {}

    # Process vector search results.
    # enumerate() starts at 1 because RRF uses 1-based ranking.
    for rank, result in enumerate(vector_results, start=1):

        # Extract the actual DocumentChunk object.
        chunk = result["chunk"]

        # Get the unique ID of the chunk.
        chunk_id = chunk.chunk_id

        # Calculate the vector search contribution.
        # Higher-ranked results receive higher RRF contributions.
        scores[chunk_id] = scores.get(chunk_id, 0) + (
            1 / (k + rank)
        )

        # Preserve the chunk and its vector search metadata.
        results_by_id.setdefault(
            chunk_id,
            {
                "chunk": chunk,
                "filename": result["filename"],
                "cosine_distance": result["cosine_distance"],
                "cosine_similarity": result["cosine_similarity"],
                "keyword_score": None,
            },
        )

    # Process keyword search results.
    for rank, result in enumerate(keyword_results, start=1):

        # Extract the actual DocumentChunk object.
        chunk = result["chunk"]

        # Get the unique ID of the chunk.
        chunk_id = chunk.chunk_id

        # Calculate the keyword search contribution.
        # If the chunk also appeared in vector search,
        # add this contribution to its existing RRF score.
        scores[chunk_id] = scores.get(chunk_id, 0) + (
            1 / (k + rank)
        )

        # Preserve keyword metadata.
        if chunk_id not in results_by_id:
            # This chunk appeared only in keyword search.
            results_by_id[chunk_id] = {
                "chunk": chunk,
                "filename": result["filename"],
                "cosine_distance": None,
                "cosine_similarity": None,
                "keyword_score": result["keyword_score"],
            }
        else:
            # This chunk appeared in both searches.
            # Add its keyword score without losing vector metadata.
            results_by_id[chunk_id]["keyword_score"] = (
                result["keyword_score"]
            )

    # Sort unique chunk IDs by their combined RRF scores.
    # reverse=True puts the highest-scoring chunks first.
    ranked_chunk_ids = sorted(
        scores,
        key=scores.get,
        reverse=True,
    )

    # Attach the final RRF score to each result.
    # Return all results in descending RRF order.
    return [
        {
            **results_by_id[chunk_id],
            "rrf_score": scores[chunk_id],
        }
        for chunk_id in ranked_chunk_ids
    ]
