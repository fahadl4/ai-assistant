
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.message import MessageResponse


class ConversationCreate(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
        description="The employee's first question.",
    )


class ConversationResponse(BaseModel):
    conversation_id: int
    title: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True
    }


class ConversationDetailResponse(ConversationResponse):
    messages: list["MessageResponse"] = Field(
        default_factory=list
    )
