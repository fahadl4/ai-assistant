from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.schemas.user import UserRegistration
from app.services import user_service


@pytest.fixture
def create(monkeypatch):
    async def create(permission_keys, allowed=False, is_super_admin=False):
        """Create a user as someone who has manage_users."""
        create_user = AsyncMock(return_value=SimpleNamespace(user_id=2))
        monkeypatch.setattr(user_service, "has_permission", AsyncMock(return_value=allowed))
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
async def test_choosing_permissions_requires_manage_permissions(create):
    with pytest.raises(HTTPException) as error:
        await create(["view_salary_info"])

    assert error.value.status_code == 403


@pytest.mark.anyio
@pytest.mark.parametrize(
    "options",
    [
        {"permission_keys": []},
        {"permission_keys": ["view_salary_info"], "allowed": True},
        {"permission_keys": ["view_salary_info"], "is_super_admin": True},
    ],
)
async def test_allowed_user_creation(create, options):
    create_user = await create(**options)

    create_user.assert_awaited_once()
