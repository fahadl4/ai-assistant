
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.rag.embeddings.embedding_service import generate_embeddings


@pytest.mark.anyio
async def test_generate_embeddings_with_empty_input():
    # No client should be created when the input is empty.
    with patch(
        "app.rag.embeddings.embedding_service.AsyncOpenAI"
    ) as mock_client_class:

        result = await generate_embeddings([])

        assert result == []
        mock_client_class.assert_not_called()


@pytest.mark.anyio
async def test_generate_embeddings_with_multiple_texts():
    fake_embeddings = [
        [0.1] * 1536,
        [0.2] * 1536,
    ]

    # Mock the API response.
    mock_response = MagicMock()
    mock_response.data = [
        MagicMock(embedding=embedding)
        for embedding in fake_embeddings
    ]

    # Mock the embeddings API.
    mock_client = MagicMock()
    mock_client.embeddings.create = AsyncMock(
        return_value=mock_response
    )

    # Mock the async context manager.
    mock_client_class = MagicMock()
    mock_client_class.return_value.__aenter__ = AsyncMock(
        return_value=mock_client
    )
    mock_client_class.return_value.__aexit__ = AsyncMock(
        return_value=None
    )

    with patch(
        "app.rag.embeddings.embedding_service.AsyncOpenAI",
        return_value=mock_client_class.return_value,
    ) as mock_openai:

        result = await generate_embeddings(
            ["First chunk", "Second chunk"]
        )

        assert len(result) == 2
        assert len(result[0]) == 1536
        assert len(result[1]) == 1536

        mock_openai.assert_called_once()

        mock_client.embeddings.create.assert_awaited_once_with(
            model="openai/text-embedding-3-small",
            input=["First chunk", "Second chunk"],
        )


@pytest.mark.anyio
async def test_generate_embeddings_with_wrong_dimensions():
    # Simulate an incorrect 4096-dimensional response.
    mock_response = MagicMock()
    mock_response.data = [
        MagicMock(embedding=[0.1] * 4096)
    ]

    mock_client = MagicMock()
    mock_client.embeddings.create = AsyncMock(
        return_value=mock_response
    )

    mock_client_class = MagicMock()
    mock_client_class.return_value.__aenter__ = AsyncMock(
        return_value=mock_client
    )
    mock_client_class.return_value.__aexit__ = AsyncMock(
        return_value=None
    )

    with patch(
        "app.rag.embeddings.embedding_service.AsyncOpenAI",
        return_value=mock_client_class.return_value,
    ):

        with pytest.raises(
            ValueError,
            match="Expected 1536 dimensions",
        ):
            await generate_embeddings(["Test chunk"])
