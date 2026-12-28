
from datetime import datetime

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    """
    Schema for a new message submitted by the employee.

    The frontend only sends the message content.
    The backend determines the message role.
    """

    # Text submitted by the authenticated employee.
    content: str = Field(
        min_length=1,
        max_length=2000,
        description="The employee's message.",
    )


class MessageResponse(BaseModel):
    """
    Schema for returning a saved conversation message.
    """

    # Unique identifier of the message.
    message_id: int

    # Conversation to which this message belongs.
    conversation_id: int

    # Identifies who sent the message: user or assistant.
    role: str

    # Actual message text.
    content: str

    # Date and time when the message was created.
    created_at: datetime

    # Allow Pydantic to read values directly from SQLAlchemy models.
    model_config = {"from_attributes": True}
