
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.llm.llm_service import generate_response
from app.rag.retrieval.hybrid_search import hybrid_search


async def generate_rag_answer(
    db: AsyncSession,
    question: str,
    user_id: int,
    is_super_admin: bool = False,
    limit: int = 5,
) -> dict:

    # Step 1: Retrieve relevant document chunks.
    search_results = await hybrid_search(
        db=db,
        query=question,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=limit,
    )

    # Step 2: Handle cases where no documents were found.
    if not search_results:
        return {
            "answer": "I could not find relevant information in the available documents.",
            "sources": [],
        }

    # Step 3: Prepare document context for the LLM.
    context_parts = []

    for index, result in enumerate(search_results, start=1):
        context_parts.append(
            f"""
            Source {index}: {result['filename']}

            Content:
            {result['chunk'].content}
            """
        )

    context = "\n\n".join(context_parts)

    # Step 4: Build the prompt.
    prompt = f"""
    You are an internal company assistant.

    Answer the employee's question using ONLY the provided
    company document context.

    Instructions:
    - Do not invent information.
    - If the context does not contain the answer, say so.
    - Give a clear and concise answer.
    - Mention the source filenames used.

    Company document context:

    {context}

    Employee question:

    {question}
    """

    # Step 5: Ask DeepSeek to generate the answer.
    answer = await generate_response(prompt)

    # Step 6: Collect unique source filenames.
    sources = list(
        dict.fromkeys(
            result["filename"] for result in search_results
        )
    )

    return {
        "answer": answer,
        "sources": sources,
    }
