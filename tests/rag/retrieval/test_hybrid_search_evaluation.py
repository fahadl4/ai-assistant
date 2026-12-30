
import pytest

from app.rag.retrieval.hybrid_search import hybrid_search


EVALUATION_CASES = [
    {
        "query": "What are the rules for working remotely?",
        "expected_filenames": {"remote-work-policy.md"},
    },
    {
        "query": "What is the annual leave entitlement?",
        "expected_chunk_ids": {36, 37},
    },
    {
        "query": "How many paid sick leave days are employees entitled to?",
        "expected_chunk_ids": {36, 37},
    },
    {
        "query": "When is a medical certificate required?",
        "expected_chunk_ids": {36, 37},
    },
    {
        "query": "What are the standard working hours?",
        "expected_chunk_ids": {37},
    },
    {
        "query": "What approval is needed for remote work?",
        "expected_chunk_ids": {38},
    },
]


@pytest.mark.anyio
@pytest.mark.parametrize("evaluation_case", EVALUATION_CASES)
async def test_hybrid_search_evaluation(
    test_db_session,
    evaluation_case,
):
    results = await hybrid_search(
        db=test_db_session,
        query=evaluation_case["query"],
        user_id=1,
        is_super_admin=True,
        limit=5,
    )

    # Evaluate only the first three results.
    top_results = results[:3]

    print("\nRanked results:")

    for rank, result in enumerate(top_results, start=1):
        print(
            f"Rank: {rank} | "
            f"Chunk ID: {result['chunk'].chunk_id} | "
            f"File: {result['filename']} | "
            f"RRF Score: {result['rrf_score']:.6f}"
        )

    # Every returned result must contain valid metadata.
    for result in results:
        assert result["rrf_score"] > 0
        assert result["filename"]
        assert result["chunk"].content

    print(f"\nQuestion: {evaluation_case['query']}")

    if "expected_chunk_ids" in evaluation_case:
        expected_chunk_ids = evaluation_case["expected_chunk_ids"]

        retrieved_chunk_ids = {
            result["chunk"].chunk_id
            for result in top_results
        }

        relevant_retrieved = (
            retrieved_chunk_ids & expected_chunk_ids
        )

        precision_at_3 = (
            len(relevant_retrieved) / len(top_results)
            if top_results else 0.0
        )

        recall_at_3 = (
            len(relevant_retrieved) / len(expected_chunk_ids)
        )

        print(f"Expected chunks: {expected_chunk_ids}")
        print(f"Retrieved chunks: {retrieved_chunk_ids}")
        print(f"Relevant chunks retrieved: {relevant_retrieved}")
        print(f"Precision@3: {precision_at_3:.2f}")
        print(f"Recall@3: {recall_at_3:.2f}")

    elif "expected_filenames" in evaluation_case:
        expected_filenames = evaluation_case["expected_filenames"]

        retrieved_filenames = {
            result["filename"]
            for result in top_results
        }

        relevant_filenames = (
            retrieved_filenames & expected_filenames
        )

        print(f"Expected files: {expected_filenames}")
        print(f"Retrieved files: {retrieved_filenames}")
        print(f"Relevant files: {relevant_filenames}")

        assert relevant_filenames, (
            "Hybrid search did not retrieve any expected files."
        )
