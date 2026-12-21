
import pytest

from unittest.mock import AsyncMock, MagicMock, patch

from app.rag.embeddings.embedding_service import generate_embeddings


@pytest.mark.anyio
async def test_generate_embeddings_with_empty_input():
    with patch(
        "app.rag.embeddings.embedding_service.client.embeddings.create",
        new_callable=AsyncMock,
    ) as mock_create:

        result = await generate_embeddings([])

        assert result == []
        mock_create.assert_not_called()


@pytest.mark.anyio
async def test_generate_embeddings_with_multiple_texts():
    fake_embeddings = [
        [0.1] * 1536,
        [0.2] * 1536,
    ]

    mock_response = MagicMock()
    mock_response.data = [
        MagicMock(embedding=embedding)
        for embedding in fake_embeddings
    ]

    with patch(
        "app.rag.embeddings.embedding_service.client.embeddings.create",
        new_callable=AsyncMock,
    ) as mock_create:

        mock_create.return_value = mock_response

        result = await generate_embeddings(
            ["First chunk", "Second chunk"]
        )

        assert len(result) == 2
        assert len(result[0]) == 1536
        assert len(result[1]) == 1536

        mock_create.assert_awaited_once_with(
            model="openai/text-embedding-3-small",
            input=["First chunk", "Second chunk"],
        )


@pytest.mark.anyio
async def test_generate_embeddings_with_wrong_dimensions():
    mock_response = MagicMock()
    mock_response.data = [
        MagicMock(embedding=[0.1] * 4096)
    ]

    with patch(
        "app.rag.embeddings.embedding_service.client.embeddings.create",
        new_callable=AsyncMock,
    ) as mock_create:

        mock_create.return_value = mock_response

        with pytest.raises(
            ValueError,
            match="Expected 1536 dimensions",
        ):
            await generate_embeddings(["Test chunk"])
