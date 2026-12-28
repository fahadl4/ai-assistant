
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.rag.llm.answer_service import generate_rag_answer
from app.services.conversation_service import get_user_conversation
from app.services.message_service import (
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

    Retrieve previous messages, save the employee's message,
    generate an AI response using authorized company documents,
    and save the assistant's response.

    Returns:
        dict: The employee's message, AI answer, and sources.
        None: If the conversation does not belong to the current user.
    """

    # Verify that the conversation exists and belongs
    # to the currently authenticated user.
    conversation = await get_user_conversation(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
    )

    # Stop if the conversation does not exist
    # or belongs to another user.
    if conversation is None:
        return None

    # Retrieve the previous conversation history.
    # This must happen before saving the new user message.
    conversation_history = await get_conversation_messages(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
    )

    # Save the employee's new message in the database.
    user_message = await save_message(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        role="user",
        content=content,
    )

    # Generate an answer using previous conversation history
    # and relevant company document context.
    result = await generate_rag_answer(
        db=db,
        question=content,
        user_id=current_user.user_id,
        is_super_admin=current_user.is_super_admin,
        conversation_history=conversation_history or [],
    )

    # Save the AI-generated answer as an assistant message.
    assistant_message = await save_message(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        role="assistant",
        content=result["answer"],
    )

    # Return both messages and the document sources.
    return {
        "user_message": user_message,
        "assistant_message": assistant_message,
        "answer": result["answer"],
        "sources": result["sources"],
    }
