from openai import AsyncOpenAI

from app.core.config import settings


# OpenRouter chat model.
CHAT_MODEL = "deepseek/deepseek-v4-flash-0731"


async def generate_response(prompt: str) -> str:
    async with AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.OPENROUTER_API_KEY,
    ) as client:

        response = await client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        )

    return response.choices[0].message.content or ""