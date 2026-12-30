from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.schemas.permission import UserPermissionsUpdate
from app.schemas.user import UserRegistration
from app.services import user_service


def holds(keys):
    async def has_permission(db, user_id, permission_key):
        return permission_key in keys

    return has_permission


@pytest.fixture
def create(monkeypatch):
    async def create(permission_keys, held=(), is_super_admin=False):
        """Create a user as someone who has manage_users."""
        create_user = AsyncMock(return_value=SimpleNamespace(user_id=2))
        monkeypatch.setattr(user_service, "has_permission", holds(held))
        monkeypatch.setattr(
            user_service, "get_role_by_id", AsyncMock(return_value=SimpleNamespace(role_id=2))
        )
        monkeypatch.setattr(
            user_service,
            "get_permission_by_key",
            AsyncMock(return_value=SimpleNamespace(permission_id=3)),
        )
        monkeypatch.setattr(user_service, "create_user", create_user)
        monkeypatch.setattr(user_service, "create_user_permission", AsyncMock())

        await user_service.create_new_user(
            AsyncMock(),
            UserRegistration(
                user_name="New",
                user_email="new@example.com",
                password="password",
                role_id=2,
                permission_keys=permission_keys,
            ),
            SimpleNamespace(user_id=1, is_super_admin=is_super_admin),
        )
        return create_user

    return create


@pytest.mark.anyio
@pytest.mark.parametrize("held", [["view_salary_info"], ["manage_permissions"]])
async def test_granting_needs_manage_permissions_and_the_permission_itself(create, held):
    with pytest.raises(HTTPException) as error:
        await create(["view_salary_info"], held=held)

    assert error.value.status_code == 403


@pytest.mark.anyio
@pytest.mark.parametrize(
    "options",
    [
        {"permission_keys": []},
        {"permission_keys": ["view_salary_info"], "held": ["manage_permissions", "view_salary_info"]},
        {"permission_keys": ["view_salary_info"], "is_super_admin": True},
    ],
)
async def test_allowed_user_creation(create, options):
    create_user = await create(**options)

    create_user.assert_awaited_once()


@pytest.mark.anyio
async def test_existing_users_can_lose_but_not_gain_permissions_you_lack(monkeypatch):
    monkeypatch.setattr(user_service, "has_permission", holds(["manage_permissions"]))
    monkeypatch.setattr(
        user_service,
        "get_user_by_id",
        AsyncMock(return_value=SimpleNamespace(user_id=2, is_super_admin=False)),
    )
    monkeypatch.setattr(
        user_service,
        "get_permission_by_key",
        AsyncMock(return_value=SimpleNamespace(permission_id=3)),
    )
    monkeypatch.setattr(user_service, "get_user_permissions", AsyncMock(return_value=[]))
    save = AsyncMock()
    monkeypatch.setattr(user_service, "create_user_permission", save)

    async def change(is_enabled):
        await user_service.assign_permissions_to_user(
            AsyncMock(),
            2,
            UserPermissionsUpdate(
                permissions=[{"permission_key": "view_hr_docs", "is_enabled": is_enabled}]
            ),
            SimpleNamespace(user_id=1, is_super_admin=False),
        )

    with pytest.raises(HTTPException) as error:
        await change(True)

    assert error.value.status_code == 403
    save.assert_not_awaited()

    await change(False)
    save.assert_awaited_once()
