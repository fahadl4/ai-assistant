
from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.crud.permission import get_permission_by_key, has_permission
from app.crud.role import get_role_by_id, get_role_by_title
from app.crud.user import (
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_count,
)
from app.crud.user_permission import (
    create_user_permission,
    get_user_permissions,
)
from app.models.permission import Permission
from app.models.user import User
from app.models.user_permission import UserPermission
from app.schemas.permission import PermissionResponse, UserPermissionsUpdate
from app.schemas.user import InitialAdminSetup, UserLogin, UserRegistration


# ============================================================
# Create First User as Super Admin
# ============================================================

async def create_initial_admin(
    db: AsyncSession,
    user_data: InitialAdminSetup,
):
    # Verify the initial admin setup secret.
    if settings.INITIAL_ADMIN_SETUP_SECRET != user_data.setup_secret:
        raise HTTPException(
            status_code=403,
            detail="Invalid Admin Setup Secret!",
        )

    try:
        # Prevent multiple requests from creating the initial
        # Super Admin simultaneously.
        await db.execute(
            text("SELECT pg_advisory_xact_lock(:lock_id)"),
            {"lock_id": 123456789},
        )

        # Only allow initial setup if no active users exist.
        user_count = await get_user_count(db)

        if user_count:
            raise HTTPException(
                status_code=409,
                detail="Initial admin has already been created",
            )

        # Retrieve the Admin role.
        admin_role = await get_role_by_title(db, "Admin")

        if not admin_role:
            raise HTTPException(
                status_code=500,
                detail="Admin role doesn't exist",
            )

        # Hash the password before storing it.
        hashed_password = hash_password(user_data.password)

        # Create the first user as Super Admin.
        new_user = await create_user(
            db,
            user_data.user_name,
            user_data.user_email,
            hashed_password,
            admin_role.role_id,
            is_super_admin=True,
        )

        # Retrieve all active permission definitions.
        result = await db.execute(
            select(Permission).where(
                Permission.deleted_at.is_(None)
            )
        )

        permissions = result.scalars().all()

        # Assign every existing permission to the Super Admin.
        for permission in permissions:
            user_permission = UserPermission(
                user_id=new_user.user_id,
                permission_id=permission.permission_id,
                is_enabled=True,
            )

            db.add(user_permission)

        # Commit the Super Admin and permission assignments together.
        await db.commit()

    except Exception:
        await db.rollback()
        raise

    # Refresh the user after committing.
    await db.refresh(new_user)

    return new_user


# ============================================================
# User Login
# ============================================================

async def login_user(
    db: AsyncSession,
    user_data: UserLogin,
):
    # Retrieve an active user by email.
    existing_user = await get_user_by_email(
        db,
        user_data.user_email,
    )

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    # Verify the submitted password.
    password_valid = verify_password(
        user_data.password,
        existing_user.hashed_password,
    )

    if not password_valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    # Generate an access token.
    token = create_access_token(existing_user.user_id)

    return {
        "access_token": token,
        "token_type": "bearer",
    }


# ============================================================
# Limit Which Permissions a User Can Give Out
# ============================================================

async def check_can_grant(
    db: AsyncSession,
    current_user: User,
    permission_keys: list[str],
):
    """
    Only allow granting permissions the current user has themselves.

    Otherwise they could give a second account more access than
    their own. Super Admin can grant everything.
    """

    if current_user.is_super_admin:
        return

    for permission_key in permission_keys:
        if not await has_permission(
            db,
            current_user.user_id,
            permission_key,
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "You can only give permissions you have yourself. "
                    f"You don't have '{permission_key}'."
                ),
            )


# ============================================================
# Create New User with Permissions
# ============================================================

async def create_new_user(
    db: AsyncSession,
    user_data: UserRegistration,
    current_user: User,
):
    # Creating a user and choosing their permissions are separate rights.
    # Without this check, manage_users alone could grant any permission.
    if user_data.permission_keys and not current_user.is_super_admin:
        has_access = await has_permission(
            db,
            current_user.user_id,
            "manage_permissions",
        )

        if not has_access:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to assign permissions.",
            )

        await check_can_grant(
            db,
            current_user,
            user_data.permission_keys,
        )

    try:
        # ---------- Validate Role ----------

        role = await get_role_by_id(
            db,
            user_data.role_id,
        )

        if role is None:
            raise HTTPException(
                status_code=404,
                detail="Role Not Found!",
            )

        # ---------- Validate Permission Keys ----------

        permission_keys = user_data.permission_keys

        # Prevent duplicate permission keys.
        if len(permission_keys) != len(set(permission_keys)):
            raise HTTPException(
                status_code=400,
                detail="Duplicate permission keys are not allowed.",
            )

        # Retrieve and validate all selected permissions
        # before creating the user.
        selected_permissions = []

        for permission_key in permission_keys:
            permission = await get_permission_by_key(
                db,
                permission_key,
            )

            if permission is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Permission '{permission_key}' doesn't exist.",
                )

            selected_permissions.append(permission)

        # ---------- Hash Password ----------

        hashed_password = hash_password(user_data.password)

        # ---------- Create User ----------

        # Normal user creation must never create a Super Admin.
        new_user = await create_user(
            db,
            user_data.user_name,
            user_data.user_email,
            hashed_password,
            role.role_id,
            is_super_admin=False,
        )

        # ---------- Assign Selected Permissions ----------

        # Assign every selected permission to the newly created user.
        for permission in selected_permissions:
            await create_user_permission(
                db,
                new_user.user_id,
                permission.permission_id,
                is_enabled=True,
            )

        # ---------- Commit Transaction ----------

        # The user and all permission assignments are saved together.
        await db.commit()

    except Exception:
        # If anything fails, undo the user creation and
        # all permission assignments.
        await db.rollback()
        raise

    # Refresh the user after a successful commit.
    await db.refresh(new_user)

    return new_user


# ============================================================
# Get Permissions for User
# ============================================================

async def get_permissions_for_user(
    db: AsyncSession,
    target_user_id: int,
    current_user: User,
):
    # Retrieve the target user.
    target_user = await get_user_by_id(
        db,
        target_user_id,
    )

    if not target_user:
        raise HTTPException(
            status_code=404,
            detail="User not found!",
        )

    # Do not expose Super Admin permission assignments.
    if target_user.is_super_admin:
        raise HTTPException(
            status_code=403,
            detail="You can't see the permissions of super admin",
        )

    # Users can view their own permissions.
    # Super Admin can view any user's permissions.
    # Other users need manage_permissions to view another user's permissions.
    if (
        current_user.user_id != target_user.user_id
        and not current_user.is_super_admin
    ):
        has_access = await has_permission(
            db,
            current_user.user_id,
            "manage_permissions",
        )

        if not has_access:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to view this user's permissions.",
            )

    # Retrieve the target user's active permission assignments.
    permissions = await get_user_permissions(
        db,
        target_user.user_id,
    )

    # Convert database rows into response schemas.
    return [
        PermissionResponse(**row._mapping)
        for row in permissions
    ]


# ============================================================
# Assign or Update Permissions for Existing User
# ============================================================

async def assign_permissions_to_user(
    db: AsyncSession,
    target_user_id: int,
    update_permissions: UserPermissionsUpdate,
    current_user: User,
):
    # Retrieve the target user.
    target_user = await get_user_by_id(
        db,
        target_user_id,
    )

    if not target_user:
        raise HTTPException(
            status_code=404,
            detail="User not found!",
        )

    # Prevent users from modifying their own permissions.
    if target_user.user_id == current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="You can't update your own permissions",
        )

    # Protect Super Admin permissions.
    if target_user.is_super_admin:
        raise HTTPException(
            status_code=403,
            detail="You can't assign permissions to Super Admin",
        )

    # Super Admin bypasses the manage_permissions check.
    # Everyone else must have manage_permissions.
    if not current_user.is_super_admin:
        has_access = await has_permission(
            db,
            current_user.user_id,
            "manage_permissions",
        )

        if not has_access:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to assign permissions.",
            )

    # Removing a permission is always allowed; only granting is limited.
    await check_can_grant(
        db,
        current_user,
        [
            permission.permission_key
            for permission in update_permissions.permissions
            if permission.is_enabled
        ],
    )

    try:
        # Process every permission in the request.
        for permission in update_permissions.permissions:

            # Find the permission definition by its unique key.
            permission_record = await get_permission_by_key(
                db,
                permission.permission_key,
            )

            if permission_record is None:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        f"Permission '{permission.permission_key}' "
                        "doesn't exist."
                    ),
                )

            # Create or update the permission assignment.
            await create_user_permission(
                db,
                target_user.user_id,
                permission_record.permission_id,
                permission.is_enabled,
            )

        # Commit all permission changes together.
        await db.commit()

        # Retrieve the updated permission assignments.
        updated_user_permissions = await get_user_permissions(
            db,
            target_user.user_id,
        )

        return [
            PermissionResponse(**row._mapping)
            for row in updated_user_permissions
        ]

    except Exception:
        # Undo all permission changes if anything fails.
        await db.rollback()
        raise
