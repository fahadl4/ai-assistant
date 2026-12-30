
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.permission import get_all_permissions
from app.models.permission import Permission


async def get_available_permissions(
    db: AsyncSession,
) -> list[Permission]:
    """Return all active permissions available in the system."""

    return await get_all_permissions(db)
