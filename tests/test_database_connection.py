import pytest
from sqlalchemy import text


@pytest.mark.anyio
async def test_database_connection(test_db_session):
    result = await test_db_session.execute(text("SELECT 1"))

    assert result.scalar_one() == 1