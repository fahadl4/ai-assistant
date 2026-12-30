
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def save_message(
    db: AsyncSession,
    conversation_id: int,
    current_user: User,
    role: str,
    content: str,
) -> Message | None:
    """
    Save a message in an active conversation owned by the user.

    Returns:
        Message: The newly saved message.
        None: If the conversation does not exist, is deleted,
              or belongs to another user.
    """

    # Find the active conversation belonging to the current user.
    result = await db.execute(
        select(Conversation).where(
            Conversation.conversation_id == conversation_id,
            Conversation.user_id == current_user.user_id,
            Conversation.deleted_at.is_(None),
        )
    )

    conversation = result.scalar_one_or_none()

    # Do not save messages in deleted or inaccessible conversations.
    if conversation is None:
        return None

    # Create the new message.
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
    )

    # Add the new message to the database session.
    db.add(message)

    # Update the conversation's last-updated timestamp.
    conversation.updated_at = func.now()

    # Save the message and conversation timestamp together.
    await db.commit()

    # Load database-generated values.
    await db.refresh(message)

    return message


async def get_conversation_messages(
    db: AsyncSession,
    conversation_id: int,
    current_user: User,
) -> list[Message] | None:
    """
    Retrieve all active messages, oldest first.

    Deleted messages and inaccessible conversations are excluded.

    Returns:
        list[Message]: Active messages in chronological order.
        None: If the conversation does not exist, is deleted,
              or belongs to another user.
    """

    # Verify that the conversation exists and belongs to the user.
    conversation_result = await db.execute(
        select(Conversation).where(
            Conversation.conversation_id == conversation_id,
            Conversation.user_id == current_user.user_id,
            Conversation.deleted_at.is_(None),
        )
    )

    conversation = conversation_result.scalar_one_or_none()

    # Do not return messages from inaccessible conversations.
    if conversation is None:
        return None

    # Retrieve active messages in chronological order.
    message_result = await db.execute(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.deleted_at.is_(None),
        )
        .order_by(
            Message.created_at.asc(),
            Message.message_id.asc(),
        )
    )

    return list(message_result.scalars().all())


def completed_history(messages: list[Message]) -> list[Message]:
    """
    Select the messages to send to the LLM as conversation history.

    Returns the last 20 messages from completed exchanges, oldest
    first. Unanswered user messages are excluded.
    """

    # Identify completed user/assistant exchanges.
    completed_messages = []
    pending_user_message = None

    for message in messages:

        if message.role == "user":
            # Keep the latest unanswered user message pending.
            pending_user_message = message

        elif message.role == "assistant":  # noqa: SIM102
            # Include the user message only when an assistant
            # response exists for it.
            if pending_user_message is not None:
                completed_messages.extend(
                    [pending_user_message, message]
                )

                pending_user_message = None

    # Return the latest 20 messages, oldest first.
    return completed_messages[-20:]
