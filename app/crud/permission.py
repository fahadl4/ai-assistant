
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permission import Permission
from app.models.user_permission import UserPermission


async def get_permission_by_key(
    db: AsyncSession,
    permission_key: str,
) -> Permission | None:
    """Get one active permission by its key."""

    result = await db.execute(
        select(Permission).where(
            Permission.permission_key == permission_key,
            Permission.deleted_at.is_(None),
        )
    )

    return result.scalar_one_or_none()


async def get_all_permissions(
    db: AsyncSession,
) -> list[Permission]:
    """Get all active permissions."""

    result = await db.execute(
        select(Permission)
        .where(Permission.deleted_at.is_(None))
        .order_by(Permission.permission_id)
    )

    return list(result.scalars().all())


async def has_permission(
    db: AsyncSession,
    user_id: int,
    permission_key: str,
) -> bool:
    """Check whether a user has an active, enabled permission."""

    result = await db.execute(
        select(UserPermission)
        .join(
            Permission,
            Permission.permission_id == UserPermission.permission_id,
        )
        .where(
            UserPermission.user_id == user_id,
            Permission.permission_key == permission_key,
            UserPermission.is_enabled.is_(True),
            UserPermission.deleted_at.is_(None),
            Permission.deleted_at.is_(None),
        )
    )

    return result.scalar_one_or_none() is not None
