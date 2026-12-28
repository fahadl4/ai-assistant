
import pytest

from app.rag.llm.answer_service import generate_rag_answer


@pytest.mark.anyio
async def test_generate_rag_answer():
    # Use your existing superadmin account.
    user_id = 1
    is_super_admin = True

    from app.db.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await generate_rag_answer(
            db=db,
            question="What security rules must employees follow when working remotely?",
            user_id=user_id,
            is_super_admin=is_super_admin,
            limit=3,
        )

    print("\nGenerated answer:")
    print(result["answer"])

    print("\nSources:")
    print(result["sources"])

    assert isinstance(result["answer"], str)
    assert result["answer"].strip()
    assert isinstance(result["sources"], list)
    assert len(result["sources"]) > 0
