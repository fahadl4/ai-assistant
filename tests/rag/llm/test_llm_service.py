import pytest

from app.rag.llm.llm_service import generate_response


@pytest.mark.anyio
async def test_deepseek_response():
    response = await generate_response(
        "Explain what a RAG system is in two sentences."
    )

    print("\nDeepSeek response:", response)

    assert isinstance(response, str)
    assert response.strip()