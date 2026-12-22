
import pytest

from app.rag.retrieval.hybrid_search import hybrid_search


EVALUATION_CASES = [
    {
        "query": "What is the annual leave entitlement?",
        "expected_document_ids": {28, 29},
    },
    {
        "query": "How many paid sick leave days are employees entitled to?",
        "expected_document_ids": {28, 29},
    },
    {
        "query": "When is a medical certificate required?",
        "expected_document_ids": {28, 29},
    },
    {
        "query": "What are the standard working hours?",
        "expected_document_ids": {29},
    },
    {
        "query": "What approval is needed for remote work?",
        "expected_document_ids": {29},
    },
]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "evaluation_case",
    EVALUATION_CASES,
)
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

    returned_document_ids = {
        result["chunk"].document_id
        for result in results
    }

    expected_document_ids = evaluation_case[
        "expected_document_ids"
    ]

    retrieved_expected_documents = (
        returned_document_ids & expected_document_ids
    )

    # Display the evaluation results.
    print(f"\nQuestion: {evaluation_case['query']}")
    print(f"Expected documents: {expected_document_ids}")
    print(f"Retrieved documents: {returned_document_ids}")
    print(f"Relevant documents retrieved: {retrieved_expected_documents}")

    # At least one expected document must be retrieved.
    assert retrieved_expected_documents, (
        "Hybrid search did not retrieve any expected documents."
    )

    # Every result must contain valid retrieval metadata.
    for result in results:
        assert result["rrf_score"] > 0
        assert result["filename"]
        assert result["chunk"].content
