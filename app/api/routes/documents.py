
from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import require_permission
from app.db.database import get_db
from app.models.user import User
from app.services.document_service import upload_documents

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


@router.post("/upload")
async def upload_documents_route(
    files: list[UploadFile] = File(...),
    document_permissions: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_permission("manage_documents")
    ),
):
    """
    Upload multiple Markdown documents.

    Requires manage_documents permission.
    Each document receives its own permission assignments.
    """

    return await upload_documents(
        db=db,
        files=files,
        document_permissions=document_permissions,
        current_user=current_user,
    )
