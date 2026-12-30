
from typing import Any

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessage

from app.core.config import settings


# OpenRouter chat model.
CHAT_MODEL = "deepseek/deepseek-v4-flash-0731"


async def generate_response(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
    tool_choice: str | dict[str, Any] | None = None,
) -> ChatCompletionMessage:
    """
    Generate an LLM response using structured chat messages.

    Args:
        messages: System instructions and conversation messages.
        tools: Optional tools the model can call.
        tool_choice: Controls whether the model can or must call a tool.

    Returns:
        The complete assistant message, including any tool calls.
    """

    if not messages:
        raise ValueError("At least one chat message is required.")

    request_arguments: dict[str, Any] = {
        "model": CHAT_MODEL,
        "messages": messages,
    }

    if tools is not None:
        request_arguments["tools"] = tools

    if tool_choice is not None:
        request_arguments["tool_choice"] = tool_choice

    async with AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.OPENROUTER_API_KEY,
    ) as client:

        response = await client.chat.completions.create(
            **request_arguments
        )

    return response.choices[0].message
