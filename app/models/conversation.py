
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.models.message import Message
    from app.models.user import User


class Conversation(Base):
    """
    Stores a conversation between an employee and the AI assistant.

    Each conversation belongs to one user and can contain multiple messages.
    Conversations use soft deletion instead of physical deletion.
    """

    __tablename__ = "conversations"

    __table_args__ = (
        Index("ix_conversations_user_id", "user_id"),
    )

    # Unique ID for each conversation.
    conversation_id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # ID of the employee who owns this conversation.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id"),
        nullable=False
    )

    # Conversation title, usually based on the employee's first question.
    title: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    # Date and time when the conversation was created.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Date and time when the conversation was last updated.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # NULL means the conversation is active.
    # A timestamp means the conversation has been soft-deleted.
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationship with the employee who owns this conversation.
    user: Mapped["User"] = relationship(
        back_populates="conversations"
    )

    # Relationship with messages belonging to this conversation.
    # No delete cascade is configured because we use soft deletion.
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        order_by="Message.created_at"
    )
