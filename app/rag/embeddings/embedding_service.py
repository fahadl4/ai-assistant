
from openai import AsyncOpenAI

from app.core.config import settings


# OpenRouter embedding model.
MODEL = "openai/text-embedding-3-small"

# This model returns vectors containing 1536 numerical values.
EMBEDDING_DIMENSIONS = 1536


# Create an asynchronous OpenAI-compatible client.
client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.OPENROUTER_API_KEY,
)


async def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate an embedding vector for each input text.

    Args:
        texts: A list of texts to convert into embeddings.

    Returns:
        A list of embedding vectors.
        Each vector contains 1536 floating-point numbers.

    Raises:
        ValueError: If the number of returned embeddings or
                    their dimensions are incorrect.
    """

    # Avoid making an API request when there is no input.
    if not texts:
        return []

    # Send all input texts to OpenRouter in one API request.
    response = await client.embeddings.create(
        model=MODEL,
        input=texts,
    )

    # Extract the embedding vectors from the API response.
    embeddings = [
        item.embedding
        for item in response.data
    ]

    # Ensure that every input text received an embedding.
    if len(embeddings) != len(texts):
        raise ValueError(
            "Embedding count does not match input count."
        )

    # Ensure that every vector matches our PostgreSQL vector column.
    for embedding in embeddings:
        if len(embedding) != EMBEDDING_DIMENSIONS:
            raise ValueError(
                f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
                f"got {len(embedding)}."
            )

    return embeddings
