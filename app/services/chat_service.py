
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.rag.llm.answer_service import generate_rag_answer
from app.services.conversation_service import get_user_conversation
from app.services.message_service import (
    completed_history,
    get_conversation_messages,
    save_message,
)


async def send_message(
    db: AsyncSession,
    conversation_id: int,
    current_user: User,
    content: str,
) -> dict | None:
    """
    Send a message in an existing conversation.

    Retrieve completed conversation history, save the employee's
    message, generate an answer, and save the assistant's response.

    Returns:
        dict: The employee's message, AI answer, and sources.
        None: If the conversation does not belong to the current user.
    """

    # Reject empty messages.
    if not content or not content.strip():
        raise ValueError("Message content cannot be empty.")

    # Verify that the conversation exists and belongs
    # to the currently authenticated user.
    conversation = await get_user_conversation(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
    )

    if conversation is None:
        return None

    # Retrieve previous conversation messages.
    # This happens before saving the current user message.
    conversation_history = await get_conversation_messages(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
    )

    # Save the employee's new message.
    user_message = await save_message(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        role="user",
        content=content.strip(),
    )

    if user_message is None:
        return None

    # Generate an answer using the authenticated user's permissions.
    # The current question is passed separately from conversation history.
    result = await generate_rag_answer(
        db=db,
        question=content.strip(),
        user_id=current_user.user_id,
        is_super_admin=current_user.is_super_admin,
        conversation_history=completed_history(
            conversation_history or []
        ),
    )

    # Do not save an empty assistant response.
    answer = result["answer"].strip()

    if not answer:
        raise RuntimeError(
            "Cannot save an empty assistant response."
        )

    # Save the completed assistant response.
    assistant_message = await save_message(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        role="assistant",
        content=answer,
    )

    if assistant_message is None:
        raise RuntimeError(
            "Could not save the assistant response."
        )

    return {
        "user_message": user_message,
        "assistant_message": assistant_message,
        "answer": answer,
        "sources": result["sources"],
    }
