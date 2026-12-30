
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.rag.llm import llm_service


@pytest.mark.anyio
async def test_generate_response_sends_messages_to_openrouter(monkeypatch):
    """Verify that structured messages are sent to the chat API."""

    expected_response = SimpleNamespace(
        content="A RAG system retrieves relevant information and uses it to generate an answer.",
        tool_calls=None,
    )

    mock_completion_create = AsyncMock(
        return_value=SimpleNamespace(
            choices=[
                SimpleNamespace(message=expected_response)
            ]
        )
    )

    mock_client = MagicMock()
    mock_client.chat.completions.create = mock_completion_create

    mock_client_context = MagicMock()
    mock_client_context.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client_context.__aexit__ = AsyncMock(return_value=None)

    mock_openai_client = MagicMock(return_value=mock_client_context)

    monkeypatch.setattr(
        llm_service,
        "AsyncOpenAI",
        mock_openai_client,
    )

    messages = [
        {
            "role": "system",
            "content": "You are a helpful assistant.",
        },
        {
            "role": "user",
            "content": "Explain what a RAG system is.",
        },
    ]

    response = await llm_service.generate_response(
        messages=messages,
    )

    assert response is expected_response

    mock_openai_client.assert_called_once()

    mock_completion_create.assert_awaited_once_with(
        model=llm_service.CHAT_MODEL,
        messages=messages,
    )


@pytest.mark.anyio
async def test_generate_response_sends_tools_and_tool_choice(monkeypatch):
    """Verify that tools and tool_choice reach the chat API."""

    expected_response = SimpleNamespace(
        content=None,
        tool_calls=[],
    )

    mock_completion_create = AsyncMock(
        return_value=SimpleNamespace(
            choices=[
                SimpleNamespace(message=expected_response)
            ]
        )
    )

    mock_client = MagicMock()
    mock_client.chat.completions.create = mock_completion_create

    mock_client_context = MagicMock()
    mock_client_context.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client_context.__aexit__ = AsyncMock(return_value=None)

    mock_openai_client = MagicMock(return_value=mock_client_context)

    monkeypatch.setattr(
        llm_service,
        "AsyncOpenAI",
        mock_openai_client,
    )

    messages = [
        {
            "role": "system",
            "content": "Search company documents before answering.",
        },
        {
            "role": "user",
            "content": "What is our leave policy?",
        },
    ]

    tools = [
        {
            "type": "function",
            "function": {
                "name": "search_documents",
                "description": "Search company documents.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
        }
    ]

    response = await llm_service.generate_response(
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )

    assert response is expected_response

    mock_completion_create.assert_awaited_once_with(
        model=llm_service.CHAT_MODEL,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )


@pytest.mark.anyio
async def test_generate_response_rejects_empty_messages():
    """An empty message list should raise ValueError."""

    with pytest.raises(ValueError, match="At least one chat message"):
        await llm_service.generate_response(messages=[])
