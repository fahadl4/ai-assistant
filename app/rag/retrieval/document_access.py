
from sqlalchemy import exists, select

from app.models.document import Document
from app.models.document_permission import DocumentPermission
from app.models.permission import Permission
from app.models.user_permission import UserPermission


def document_access_condition(
    user_id: int,
    is_super_admin: bool = False,
):
    # Super admins bypass document permission checks.
    # Return True so SQLAlchemy does not restrict documents by permissions.
    if is_super_admin:
        return True

    # Check whether the document has at least one active permission requirement.
    # Documents without assigned permissions must not be accessible to regular users.
    has_required_permissions = exists(
        select(1).where(
            # Match permission assignments belonging to the current document.
            DocumentPermission.document_id == Document.document_id,

            # Ignore soft-deleted document permission assignments.
            DocumentPermission.deleted_at.is_(None),
        )
    )

    # Check whether the document has at least one required permission
    # that the current user does not have enabled.
    has_missing_required_permission = exists(
        select(1)
        .select_from(DocumentPermission)
        .where(
            # Only examine permission assignments belonging to this document.
            DocumentPermission.document_id == Document.document_id,

            # Ignore soft-deleted document permission assignments.
            DocumentPermission.deleted_at.is_(None),

            # Look for a required permission for which no valid user
            # permission assignment exists.
            ~exists(
                select(1)
                .select_from(UserPermission)
                .join(
                    Permission,
                    Permission.permission_id == UserPermission.permission_id,
                )
                .where(
                    # Only check permissions assigned to the current user.
                    UserPermission.user_id == user_id,

                    # Match the user's permission to the document's requirement.
                    UserPermission.permission_id == DocumentPermission.permission_id,

                    # The user's permission assignment must be enabled.
                    UserPermission.is_enabled.is_(True),

                    # Ignore soft-deleted user permission assignments.
                    UserPermission.deleted_at.is_(None),

                    # Ignore soft-deleted permission definitions.
                    Permission.deleted_at.is_(None),
                )
            )
        )
    )

    # A document is accessible only when:
    # 1. It has at least one active permission requirement.
    # 2. None of its required permissions are missing from the user.
    #
    # '&' means SQL AND.
    # '~' means SQL NOT.
    return has_required_permissions & ~has_missing_required_permission
