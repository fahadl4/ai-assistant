
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import require_permission
from app.db.database import get_db
from app.models.user import User
from app.services.document_storage_service import save_original_document

# Create the documents router.
router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


@router.post("/upload")
async def upload_documents(
    # Accept multiple uploaded files in one request.
    files: list[UploadFile] = File(...),

    # Provide a database session for future document ingestion.
    db: AsyncSession = Depends(get_db),

    # Authenticate the user and check the manage_documents permission.
    # The dependency returns the authenticated user.
    current_user: User = Depends(
        require_permission("manage_documents")
    ),
):
    # Store the result of each individual file upload.
    results = []

    # Process each uploaded file separately.
    for upload_file in files:
        try:
            # Save the original file in filesystem storage.
            # The returned path is relative to DOCUMENT_STORAGE_PATH.
            storage_path = await save_original_document(upload_file)

            # Record a successful upload.
            results.append({
                "filename": upload_file.filename,
                "storage_path": storage_path,
                "status": "uploaded",
            })

        except ValueError as error:
            # Handle validation errors such as unsupported extensions
            # or files exceeding the maximum allowed size.
            results.append({
                "filename": upload_file.filename,
                "status": "failed",
                "error": str(error),
            })

        except Exception:
            # Avoid exposing internal server errors to the client.
            results.append({
                "filename": upload_file.filename,
                "status": "failed",
                "error": "An unexpected error occurred while uploading the file.",
            })

    # Return a summary of all files processed.
    return {
        "total_files": len(files),

        # Count successfully uploaded files.
        "uploaded_files": sum(
            result["status"] == "uploaded"
            for result in results
        ),

        # Count failed uploads.
        "failed_files": sum(
            result["status"] == "failed"
            for result in results
        ),

        "results": results,
    }
