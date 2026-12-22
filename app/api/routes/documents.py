from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.permissions import require_permission
from app.db.database import get_db
from app.models.user import User
from app.rag.ingestion.ingest_document import ingest_document
from app.services.document_storage_service import save_original_document

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


@router.post("/upload")
async def upload_documents(
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_permission("manage_documents")
    ),
):
    # Store the result of each uploaded file.
    results = []

    # Process each uploaded file separately.
    for upload_file in files:
        original_filename = upload_file.filename or "unknown"

        try:
            # Step 1: Save the original uploaded file.
            storage_path = await save_original_document(upload_file)

            # Step 2: Determine the file extension.
            extension = Path(original_filename).suffix.lower()

            # Step 3: Other formats will be processed once
            # the AI document conversion component is implemented.
            if extension != ".md":
                results.append({
                    "filename": original_filename,
                    "storage_path": storage_path,
                    "status": "saved_pending_conversion",
                })
                continue

            # Step 4: Get the actual location of the saved file.
            full_storage_path = (
                settings.DOCUMENT_STORAGE_PATH / storage_path
            )

            # Step 5: Read the saved Markdown file.
            markdown_content = full_storage_path.read_text(
                encoding="utf-8"
            )

            # Step 6: Pass the Markdown content to our existing
            # ingestion function.
            document = await ingest_document(
                db=db,
                title=Path(original_filename).stem,
                original_filename=original_filename,
                markdown_content=markdown_content,
                uploaded_by=current_user.user_id,
                storage_path=storage_path,
            )

            # Step 7: Record successful ingestion.
            results.append({
                "filename": original_filename,
                "storage_path": storage_path,
                "document_id": document.document_id,
                "status": "ingested",
            })

        except ValueError as error:
            results.append({
                "filename": original_filename,
                "status": "failed",
                "error": str(error),
            })

        except Exception:
            results.append({
                "filename": original_filename,
                "status": "failed",
                "error": (
                    "An unexpected error occurred while processing "
                    "the document."
                ),
            })

    # Return a summary of the entire upload request.
    return {
        "total_files": len(files),
        "ingested_files": sum(
            result["status"] == "ingested"
            for result in results
        ),
        "pending_conversion_files": sum(
            result["status"] == "saved_pending_conversion"
            for result in results
        ),
        "failed_files": sum(
            result["status"] == "failed"
            for result in results
        ),
        "results": results,
    }