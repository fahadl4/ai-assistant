
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.models.conversation import Conversation


class Message(Base):
    """
    Stores an individual message in a conversation.

    A message can be sent by either the employee or the AI assistant.
    Messages use soft deletion instead of physical deletion.
    """

    __tablename__ = "messages"

    __table_args__ = (
        Index(
            "ix_messages_conversation_id_created_at",
            "conversation_id",
            "created_at"
        ),
    )

    # Unique ID for each message.
    message_id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # ID of the conversation this message belongs to.
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.conversation_id"),
        nullable=False
    )

    # Identifies who sent the message: user or assistant.
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    # Actual message content.
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Date and time when the message was created.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # NULL means the message is active.
    # A timestamp means the message has been soft-deleted.
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationship with the parent conversation.
    conversation: Mapped["Conversation"] = relationship(
        back_populates="messages"
    )
