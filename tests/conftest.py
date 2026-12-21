
import pytest

from app.db.database import AsyncSessionLocal, engine


@pytest.fixture
async def test_db_session():
    try:
        async with AsyncSessionLocal() as session:
            yield session
    finally:
        # Dispose pooled connections so they aren't reused
        # by another test running in a different event loop.
        await engine.dispose()
