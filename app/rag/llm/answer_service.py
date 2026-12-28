
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.rag.llm.llm_service import generate_response
from app.rag.retrieval.hybrid_search import hybrid_search


async def rewrite_question(
    question: str,
    conversation_history: list[Message],
) -> str:
    """
    Convert a follow-up question into a standalone question.

    This helps the retrieval system understand questions
    that depend on previous messages.

    Example:
        Previous question: What is the annual leave policy?
        Follow-up: How many days can I get?

        Rewritten question:
        How many annual leave days are employees entitled to?
    """

    # If there is no previous conversation, the question
    # can be used directly for retrieval.
    if not conversation_history:
        return question

    # Build conversation history as readable text.
    history = "\n".join(
        f"{message.role}: {message.content}"
        for message in conversation_history
    )

    # Ask the LLM to make the latest question understandable
    # without requiring the previous conversation.
    prompt = f"""
    You rewrite employee questions for a company document search system.

    Use the conversation history to understand the latest question.

    Rules:
    - Rewrite the latest question as a standalone question.
    - Preserve the original meaning.
    - Do not answer the question.
    - Do not add information that is not present in the conversation.
    - If the latest question is already standalone, keep its meaning.
    - Return only the rewritten question.

    Conversation history:
    {history}

    Latest question:
    {question}
    """

    # Generate the standalone question.
    rewritten_question = await generate_response(prompt)

    # Return the original question if the LLM produces an empty response.
    return rewritten_question.strip() or question


async def generate_rag_answer(
    db: AsyncSession,
    question: str,
    user_id: int,
    is_super_admin: bool = False,
    conversation_history: list[Message] | None = None,
    limit: int = 5,
) -> dict:
    """
    Generate an answer using authorized company documents
    and previous conversation messages.

    Previous messages help the assistant understand follow-up
    questions, while document retrieval provides factual context.
    """

    # Use an empty list when no conversation history is provided.
    if conversation_history is None:
        conversation_history = []

    # Convert the latest question into a standalone question
    # before performing document retrieval.
    search_query = await rewrite_question(
        question=question,
        conversation_history=conversation_history,
    )

    # Search company documents using the standalone question.
    # Existing permission checks are applied inside hybrid_search.
    search_results = await hybrid_search(
        db=db,
        query=search_query,
        user_id=user_id,
        is_super_admin=is_super_admin,
        limit=limit,
    )

    # Return a fallback response when no relevant documents are found.
    if not search_results:
        return {
            "answer": (
                "I could not find relevant information "
                "in the available company documents."
            ),
            "sources": [],
        }

    # Prepare document context from the retrieved chunks.
    context_parts = []

    for index, result in enumerate(search_results, start=1):
        context_parts.append(
            f"""
            Source {index}: {result['filename']}

            Content:
            {result['chunk'].content}
            """
        )

    # Combine all retrieved document chunks into one context string.
    context = "\n\n".join(context_parts)

    # Prepare previous conversation messages for the answer prompt.
    history = "\n".join(
        f"{message.role}: {message.content}"
        for message in conversation_history
    )

    # Create the final prompt using document context and conversation history.
    prompt = f"""
    You are an internal company assistant.

    Answer the employee's latest question using ONLY the
    provided company document context.

    Instructions:
    - Use conversation history to understand the employee's question.
    - Use company documents as the source of factual information.
    - Do not treat previous assistant answers as authoritative documents.
    - Do not invent information.
    - If the documents do not contain the answer, say so.
    - Give a clear and concise answer.
    - Mention the source filenames used.

    Previous conversation:
    {history if history else "No previous conversation."}

    Company document context:
    {context}

    Employee's latest question:
    {question}
    """

    # Generate the answer using the LLM.
    answer = await generate_response(prompt)

    # Collect unique filenames from the retrieved documents.
    sources = list(
        dict.fromkeys(
            result["filename"]
            for result in search_results
        )
    )

    # Return the answer and its document sources.
    return {
        "answer": answer,
        "sources": sources,
    }
