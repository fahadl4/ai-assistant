
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.database import get_db
from app.schemas.permission import PermissionOption
from app.services.permission_service import get_available_permissions

router = APIRouter(
    prefix="/permissions",
    tags=["Permissions"],
)


@router.get(
    "/",
    response_model=list[PermissionOption],
    dependencies=[Depends(get_current_user)],
)
async def list_permissions(
    db: AsyncSession = Depends(get_db),
):
    return await get_available_permissions(db)
