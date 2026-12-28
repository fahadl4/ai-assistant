
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def create_conversation(
    db: AsyncSession,
    current_user: User,
    title: str,
) -> Conversation:
    """
    Create a new conversation for the authenticated user.

    The conversation title is limited to 255 characters.
    """

    # Create the conversation using the authenticated user's ID.
    conversation = Conversation(
        user_id=current_user.user_id,
        title=title[:255],
    )

    # Add the new conversation to the database session.
    db.add(conversation)

    # Save the conversation to PostgreSQL.
    await db.commit()

    # Load database-generated values such as conversation_id and timestamps.
    await db.refresh(conversation)

    return conversation


async def get_user_conversation(
    db: AsyncSession,
    conversation_id: int,
    current_user: User,
) -> Conversation | None:
    """
    Retrieve an active conversation belonging to the authenticated user.

    Deleted conversations are excluded.
    """

    result = await db.execute(
        select(Conversation).where(
            Conversation.conversation_id == conversation_id,
            Conversation.user_id == current_user.user_id,
            Conversation.deleted_at.is_(None),
        )
    )

    return result.scalar_one_or_none()


async def get_user_conversations(
    db: AsyncSession,
    current_user: User,
) -> list[Conversation]:
    """
    Retrieve all active conversations belonging to the authenticated user.

    Conversations are ordered by most recently updated first.
    """

    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.user_id == current_user.user_id,
            Conversation.deleted_at.is_(None),
        )
        .order_by(Conversation.updated_at.desc())
    )

    return list(result.scalars().all())


async def delete_conversation(
    db: AsyncSession,
    conversation_id: int,
    current_user: User,
) -> bool:
    """
    Soft-delete a conversation and all its active messages.

    Nothing is physically deleted from the database.

    Returns:
        True: Conversation was successfully soft-deleted.
        False: Conversation does not exist, is already deleted,
               or belongs to another user.
    """

    # Find the active conversation owned by the authenticated user.
    result = await db.execute(
        select(Conversation).where(
            Conversation.conversation_id == conversation_id,
            Conversation.user_id == current_user.user_id,
            Conversation.deleted_at.is_(None),
        )
    )

    conversation = result.scalar_one_or_none()

    # Do not allow users to delete conversations they do not own.
    if conversation is None:
        return False

    # Use one UTC timestamp for the conversation and its messages.
    deletion_time = datetime.now(timezone.utc)

    # Mark the conversation as deleted.
    conversation.deleted_at = deletion_time

    # Find all active messages belonging to this conversation.
    message_result = await db.execute(
        select(Message).where(
            Message.conversation_id == conversation_id,
            Message.deleted_at.is_(None),
        )
    )

    messages = message_result.scalars().all()

    # Mark every active message as deleted.
    for message in messages:
        message.deleted_at = deletion_time

    # Save the soft-deletion changes.
    await db.commit()

    return True
