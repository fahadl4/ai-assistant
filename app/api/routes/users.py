
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import require_permission
from app.core.security import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.permission import (
    PermissionResponse,
    UserPermissionsUpdate,
)
from app.schemas.user import UserRegistration, UserResponse
from app.services.user_service import (
    assign_permissions_to_user,
    create_new_user,
    get_permissions_for_user,
)


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


# ============================================================
# Get Permissions for an Existing User
# ============================================================

@router.get(
    "/{target_user_id}/permissions",
    response_model=list[PermissionResponse],
)
async def get_specific_user_permissions(
    target_user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve permissions assigned to a specific user.

    Users can view their own permissions.
    Super Admin and users with manage_permissions
    can view other users' permissions.
    """

    return await get_permissions_for_user(
        db,
        target_user_id,
        current_user,
    )


# ============================================================
# Create New User with Permissions
# ============================================================

@router.post(
    "/new-user",
    response_model=UserResponse,
)
async def new_user(
    user_data: UserRegistration,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_permission("manage_users")
    ),
):
    """
    Create a new user with selected permissions.

    Only Super Admin or users with manage_users
    can create new user accounts. Selecting permissions
    also requires manage_permissions, and only permissions
    the current user has can be selected.
    """

    return await create_new_user(
        db,
        user_data,
        current_user,
    )


# ============================================================
# Assign or Update Permissions for Existing User
# ============================================================

@router.post(
    "/{target_user_id}/permissions",
    response_model=list[PermissionResponse],
)
async def assign_permissions(
    target_user_id: int,
    assign_permission: UserPermissionsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Assign, enable, or disable permissions for an existing user.

    Only Super Admin or users with manage_permissions
    can change another user's permissions. Except for Super Admin,
    they can only enable permissions they have themselves.
    """

    return await assign_permissions_to_user(
        db,
        target_user_id,
        assign_permission,
        current_user,
    )
