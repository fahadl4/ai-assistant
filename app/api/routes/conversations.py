
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.chat import ChatResponse
from app.schemas.conversation import (
    ConversationCreate,
    ConversationDetailResponse,
    ConversationResponse,
)
from app.schemas.message import MessageCreate
from app.services.chat_service import send_message
from app.services.conversation_service import (
    create_conversation,
    delete_conversation,
    get_user_conversation,
    get_user_conversations,
)
from app.services.message_service import get_conversation_messages

# Create the conversations API router.
router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_new_conversation(
    request: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new conversation for the authenticated user.
    """

    conversation = await create_conversation(
        db=db,
        current_user=current_user,
        title=request.question,
    )

    return conversation


@router.get(
    "",
    response_model=list[ConversationResponse],
)
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve all active conversations belonging to the user.
    """

    conversations = await get_user_conversations(
        db=db,
        current_user=current_user,
    )

    return conversations


@router.get(
    "/{conversation_id}",
    response_model=ConversationDetailResponse,
)
async def get_conversation_details(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve one conversation and its active messages.

    Users can only access their own active conversations.
    """

    # Verify conversation ownership and active status.
    conversation = await get_user_conversation(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
    )

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    # Retrieve active messages from the conversation.
    messages = await get_conversation_messages(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
    )

    return ConversationDetailResponse(
        conversation_id=conversation.conversation_id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=messages or [],
    )


@router.post(
    "/{conversation_id}/messages",
    response_model=ChatResponse,
)
async def send_conversation_message(
    conversation_id: int,
    request: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Send a message and receive an AI-generated response.

    The conversation must belong to the authenticated user
    and must not be soft-deleted.
    """

    result = await send_message(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
        content=request.content,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    return result


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_200_OK,
)
async def delete_user_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Soft-delete a conversation and all its associated messages.

    Nothing is physically removed from the database.
    Only the owner can delete the conversation.
    """

    deleted = await delete_conversation(
        db=db,
        conversation_id=conversation_id,
        current_user=current_user,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    return {
        "message": "Conversation deleted successfully."
    }
