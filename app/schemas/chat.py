
from pydantic import BaseModel

from app.schemas.message import MessageResponse


class ChatResponse(BaseModel):
    """
    Schema for returning the result of an employee chat request.
    """

    # The message submitted by the employee.
    user_message: MessageResponse

    # The response generated and saved by the AI assistant.
    assistant_message: MessageResponse

    # The AI-generated answer.
    answer: str

    # Filenames of company documents used to generate the answer.
    sources: list[str]
