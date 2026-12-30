
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.rag.llm import answer_service


def make_response(content=None, tool_calls=None):
    """Create a lightweight mock of an LLM response."""
    return SimpleNamespace(
        content=content,
        tool_calls=tool_calls or [],
    )


def make_search_tool_call(query, call_id="call_test_123"):
    """Create a mock search_documents tool call."""
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(
            name="search_documents",
            arguments=json.dumps({"query": query}),
        ),
    )


@pytest.mark.anyio
async def test_greeting_does_not_search_documents(monkeypatch):
    """A greeting should be answered without document retrieval."""
    mock_generate_response = AsyncMock(
        return_value=make_response("Hello! How can I help you?")
    )
    mock_document_search = AsyncMock(return_value=[])

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    result = await answer_service.generate_rag_answer(
        db=None,
        question="Hello",
        user_id=1,
        is_super_admin=True,
    )

    assert result["answer"] == "Hello! How can I help you?"
    assert result["sources"] == []
    mock_document_search.assert_not_called()


@pytest.mark.anyio
async def test_non_company_question_is_declined_without_search(monkeypatch):
    """A coding question should be declined under the company-only scope."""
    mock_generate_response = AsyncMock(
        return_value=make_response(
            "I can only help with company documents."
        )
    )
    mock_document_search = AsyncMock(return_value=[])

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    result = await answer_service.generate_rag_answer(
        db=None,
        question="Write a Python script to sort a list.",
        user_id=1,
        is_super_admin=True,
    )

    assert result["answer"] == "I can only help with company documents."
    assert result["sources"] == []
    mock_document_search.assert_not_called()


@pytest.mark.anyio
async def test_company_question_searches_and_generates_answer(monkeypatch):
    """A company question should search documents before answering."""
    tool_call = make_search_tool_call(
        "What security rules must employees follow when working remotely?"
    )

    mock_generate_response = AsyncMock(
        side_effect=[
            make_response(tool_calls=[tool_call]),
            make_response(
                "Employees must follow the remote working security rules."
            ),
        ]
    )

    mock_document_search = AsyncMock(
        return_value=[
            {
                "document_id": 10,
                "filename": "remote_work_policy.md",
                "content": (
                    "# Remote Work Policy\n"
                    "Employees must follow company security rules."
                ),
                "rrf_score": 0.03,
            }
        ]
    )

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    result = await answer_service.generate_rag_answer(
        db=None,
        question=(
            "What security rules must employees follow "
            "when working remotely?"
        ),
        user_id=1,
        is_super_admin=True,
    )

    assert result["answer"] == (
        "Employees must follow the remote working security rules."
    )
    assert result["sources"] == ["remote_work_policy.md"]

    mock_document_search.assert_awaited_once()

    search_arguments = mock_document_search.await_args.kwargs
    assert search_arguments["user_id"] == 1
    assert search_arguments["is_super_admin"] is True


@pytest.mark.anyio
async def test_search_receives_conversation_history(monkeypatch):
    """Conversation history should be passed as separate messages."""
    mock_generate_response = AsyncMock(
        return_value=make_response(
            "Your annual leave allowance is 24 days."
        )
    )
    mock_document_search = AsyncMock(return_value=[])

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    history = [
        SimpleNamespace(
            role="user",
            content="Tell me about annual leave.",
        ),
        SimpleNamespace(
            role="assistant",
            content="You can find the details in the leave policy.",
        ),
    ]

    await answer_service.generate_rag_answer(
        db=None,
        question="How many days do I get?",
        user_id=1,
        is_super_admin=True,
        conversation_history=history,
    )

    messages = mock_generate_response.await_args.kwargs["messages"]

    assert messages[0]["role"] == "system"

    assert messages[1] == {
        "role": "user",
        "content": "Tell me about annual leave.",
    }

    assert messages[2] == {
        "role": "assistant",
        "content": "You can find the details in the leave policy.",
    }

    assert messages[3] == {
        "role": "user",
        "content": "How many days do I get?",
    }

    assert "Tell me about annual leave." not in messages[0]["content"]


@pytest.mark.anyio
async def test_search_retries_with_different_query(monkeypatch):
    """The model should retry when the first search finds nothing."""
    first_query = "What are the employee leave rules?"
    second_query = "How many annual leave days do employees receive?"

    mock_generate_response = AsyncMock(
        side_effect=[
            make_response(
                tool_calls=[make_search_tool_call(first_query, "call_1")]
            ),
            make_response(
                tool_calls=[make_search_tool_call(second_query, "call_2")]
            ),
            make_response(
                "Employees receive 24 days of annual leave."
            ),
        ]
    )

    mock_document_search = AsyncMock(
        side_effect=[
            [],
            [
                {
                    "document_id": 20,
                    "filename": "leave_policy.md",
                    "content": (
                        "Full-time employees receive 24 days "
                        "of annual leave."
                    ),
                    "rrf_score": 0.03,
                }
            ],
        ]
    )

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    result = await answer_service.generate_rag_answer(
        db=None,
        question="What are the employee leave rules?",
        user_id=1,
        is_super_admin=True,
    )

    assert result["answer"] == (
        "Employees receive 24 days of annual leave."
    )
    assert result["sources"] == ["leave_policy.md"]
    assert mock_document_search.await_count == 2

    first_search = mock_document_search.await_args_list[0].kwargs
    second_search = mock_document_search.await_args_list[1].kwargs

    assert first_search["query"] == first_query
    assert second_search["query"] == second_query


@pytest.mark.anyio
async def test_search_stops_after_three_searches(monkeypatch):
    """The model must not perform more than three document searches."""
    mock_generate_response = AsyncMock(
        side_effect=[
            make_response(
                tool_calls=[
                    make_search_tool_call("First wording", "call_1")
                ]
            ),
            make_response(
                tool_calls=[
                    make_search_tool_call("Second wording", "call_2")
                ]
            ),
            make_response(
                tool_calls=[
                    make_search_tool_call("Third wording", "call_3")
                ]
            ),
            make_response(
                "I could not find enough information to answer."
            ),
        ]
    )

    mock_document_search = AsyncMock(return_value=[])

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    result = await answer_service.generate_rag_answer(
        db=None,
        question="What is the company policy?",
        user_id=1,
        is_super_admin=True,
    )

    assert result["answer"] == (
        "I could not find enough information to answer."
    )

    assert mock_document_search.await_count == 3

    final_call = mock_generate_response.await_args_list[-1]
    assert final_call.kwargs["tool_choice"] == "none"


@pytest.mark.anyio
async def test_sources_are_unique_across_searches(monkeypatch):
    """Repeated filenames should appear only once in the source list."""
    mock_generate_response = AsyncMock(
        side_effect=[
            make_response(
                tool_calls=[
                    make_search_tool_call("First query", "call_1")
                ]
            ),
            make_response(
                tool_calls=[
                    make_search_tool_call("Second query", "call_2")
                ]
            ),
            make_response(
                "The policy explains the employee benefits."
            ),
        ]
    )

    mock_document_search = AsyncMock(
        side_effect=[
            [
                {
                    "document_id": 10,
                    "filename": "employee_policy.md",
                    "content": "First document content.",
                    "rrf_score": 0.03,
                },
                {
                    "document_id": 11,
                    "filename": "leave_policy.md",
                    "content": "Leave policy content.",
                    "rrf_score": 0.02,
                },
            ],
            [
                {
                    "document_id": 10,
                    "filename": "employee_policy.md",
                    "content": "First document content.",
                    "rrf_score": 0.03,
                },
                {
                    "document_id": 12,
                    "filename": "benefits_policy.md",
                    "content": "Benefits policy content.",
                    "rrf_score": 0.02,
                },
            ],
        ]
    )

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    result = await answer_service.generate_rag_answer(
        db=None,
        question="What are employee benefits?",
        user_id=1,
        is_super_admin=True,
    )

    assert result["sources"] == [
        "employee_policy.md",
        "leave_policy.md",
        "benefits_policy.md",
    ]


@pytest.mark.anyio
async def test_invalid_tool_arguments_return_error(monkeypatch):
    """Invalid tool arguments should produce an error, not crash."""
    invalid_tool_call = SimpleNamespace(
        id="call_invalid",
        function=SimpleNamespace(
            name="search_documents",
            arguments='{"query": ""}',
        ),
    )

    mock_generate_response = AsyncMock(
        side_effect=[
            make_response(tool_calls=[invalid_tool_call]),
            make_response(
                "I could not find enough information to answer."
            ),
        ]
    )

    mock_document_search = AsyncMock(return_value=[])

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    result = await answer_service.generate_rag_answer(
        db=None,
        question="What is the company leave policy?",
        user_id=1,
        is_super_admin=True,
    )

    assert result["answer"] == (
        "I could not find enough information to answer."
    )

    # Invalid arguments must not reach document retrieval.
    mock_document_search.assert_not_called()

    # The model should receive the tool error in its next request.
    second_call_messages = (
        mock_generate_response.await_args_list[1].kwargs["messages"]
    )

    tool_messages = [
        message
        for message in second_call_messages
        if message["role"] == "tool"
    ]

    assert len(tool_messages) == 1
    assert "error" in tool_messages[0]["content"].lower()


@pytest.mark.anyio
async def test_empty_final_answer_raises_error(monkeypatch):
    """An empty LLM response must raise an error."""
    mock_generate_response = AsyncMock(
        return_value=make_response("   ")
    )
    mock_document_search = AsyncMock(return_value=[])

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    with pytest.raises(RuntimeError, match="empty final answer"):
        await answer_service.generate_rag_answer(
            db=None,
            question="What is the company leave policy?",
            user_id=1,
            is_super_admin=True,
        )

    mock_document_search.assert_not_called()


@pytest.mark.anyio
async def test_documents_are_sent_only_through_tool_results(monkeypatch):
    """Retrieved documents must not be embedded in system/user prompts."""
    secret_document_content = (
        "CONFIDENTIAL COMPANY POLICY: Salary information."
    )

    mock_generate_response = AsyncMock(
        side_effect=[
            make_response(
                tool_calls=[
                    make_search_tool_call("What does the salary policy say?")
                ]
            ),
            make_response("I found the relevant document."),
        ]
    )

    mock_document_search = AsyncMock(
        return_value=[
            {
                "document_id": 50,
                "filename": "salary_policy.md",
                "content": secret_document_content,
                "rrf_score": 0.03,
            }
        ]
    )

    monkeypatch.setattr(
        answer_service, "generate_response", mock_generate_response
    )
    monkeypatch.setattr(
        answer_service, "document_search", mock_document_search
    )

    await answer_service.generate_rag_answer(
        db=None,
        question="What does the salary policy say?",
        user_id=1,
        is_super_admin=True,
    )

    messages = mock_generate_response.await_args_list[1].kwargs["messages"]

    # The document must not appear in system or user messages.
    for message in messages:
        if message["role"] in ("system", "user"):
            assert secret_document_content not in message["content"]

    # It must appear in a tool result.
    tool_messages = [
        message for message in messages if message["role"] == "tool"
    ]

    assert len(tool_messages) == 1
    assert secret_document_content in tool_messages[0]["content"]


def test_prepare_tool_call_message():
    """Verify assistant tool calls use the expected message structure."""

    tool_call = make_search_tool_call(
        "What is the employee leave policy?",
        call_id="call_abc123",
    )

    response = make_response(
        content=None,
        tool_calls=[tool_call],
    )

    result = answer_service.prepare_tool_call_message(response)

    assert result == {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call_abc123",
                "type": "function",
                "function": {
                    "name": "search_documents",
                    "arguments": json.dumps(
                        {"query": "What is the employee leave policy?"}
                    ),
                },
            }
        ],
    }
