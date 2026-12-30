
from pydantic import BaseModel, ConfigDict


class PermissionAssignment(BaseModel):
    permission_key: str
    is_enabled: bool


class UserPermissionsUpdate(BaseModel):
    permissions: list[PermissionAssignment]


class PermissionResponse(BaseModel):
    permission_key: str
    description: str | None = None
    is_enabled: bool


class PermissionOption(BaseModel):
    """Represents an available permission in the permission catalogue."""

    model_config = ConfigDict(from_attributes=True)

    permission_id: int
    permission_key: str
    description: str | None = None
