
import json
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document_permission import DocumentPermission
from app.models.permission import Permission
from app.models.user import User
from app.rag.ingestion.ingest_document import ingest_document
from app.services.document_storage_service import (
    delete_original_document,
    read_original_document,
    save_original_document,
)


async def validate_document_permissions(
    db: AsyncSession,
    document_permissions: str,
    files: list[UploadFile],
) -> tuple[list[dict], dict[int, Permission]]:
    """
    Validate the permission selections provided for uploaded files.

    Each Markdown file must have at least one permission assigned.

    Returns:
        permission_data:
            Parsed permission information for each uploaded file.

        permissions_by_id:
            Active Permission records indexed by permission_id.
    """

    # Parse the JSON string received from the upload endpoint.
    # Example:
    # [
    #     {"permission_ids": [1, 2]},
    #     {"permission_ids": [3]}
    # ]
    try:
        permission_data = json.loads(document_permissions)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid document_permissions JSON.",
        )

    # Ensure that every uploaded file has a corresponding permission entry.
    if (
        not isinstance(permission_data, list)
        or len(permission_data) != len(files)
    ):
        raise HTTPException(
            status_code=400,
            detail="Provide one permission entry for each uploaded file.",
        )

    # Collect all permission IDs to retrieve them in one database query.
    all_permission_ids = set()

    for index, upload_file in enumerate(files):

        # Determine the uploaded file extension.
        extension = Path(upload_file.filename or "").suffix.lower()

        # Unsupported formats are skipped during the current phase.
        if extension != ".md":
            continue

        # Get the permission entry belonging to this file.
        entry = permission_data[index]

        if not isinstance(entry, dict):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid permission entry for file {index + 1}.",
            )

        permission_ids = entry.get("permission_ids")

        # Every Markdown document must have at least one valid permission ID.
        # Boolean values are explicitly rejected because bool is a subclass
        # of int in Python.
        if (
            not isinstance(permission_ids, list)
            or not permission_ids
            or any(
                isinstance(permission_id, bool)
                or not isinstance(permission_id, int)
                or permission_id <= 0
                for permission_id in permission_ids
            )
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"File {index + 1} must have at least one "
                    "valid permission ID."
                ),
            )

        # Prevent assigning the same permission more than once to a document.
        if len(permission_ids) != len(set(permission_ids)):
            raise HTTPException(
                status_code=400,
                detail=f"Duplicate permission IDs for file {index + 1}.",
            )

        all_permission_ids.update(permission_ids)

    # Retrieve all selected active permissions from the database.
    result = await db.execute(
        select(Permission).where(
            Permission.permission_id.in_(all_permission_ids),
            Permission.deleted_at.is_(None),
        )
    )

    permissions = result.scalars().all()

    # Create a dictionary for quick permission lookup.
    permissions_by_id = {
        permission.permission_id: permission
        for permission in permissions
    }

    # Check whether any submitted IDs are invalid or deleted.
    missing_ids = all_permission_ids - set(permissions_by_id)

    if missing_ids:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "One or more permission IDs are invalid.",
                "invalid_permission_ids": sorted(missing_ids),
            },
        )

    # Return the parsed selections and their database records.
    return permission_data, permissions_by_id


async def upload_documents(
    db: AsyncSession,
    files: list[UploadFile],
    document_permissions: str,
    current_user: User,
) -> dict:
    """
    Upload and ingest multiple Markdown documents.

    Responsibilities:
        1. Validate permission selections.
        2. Save original files.
        3. Read saved Markdown files.
        4. Ingest documents and generate chunks.
        5. Assign permissions to documents.
        6. Manage database transactions.

    Authentication and authorization are handled by the API route.
    """

    # Step 1: Validate all permission selections before processing files.
    permission_data, permissions_by_id = (
        await validate_document_permissions(
            db=db,
            document_permissions=document_permissions,
            files=files,
        )
    )

    # Store the processing result of each uploaded file.
    results = []

    # Step 2: Process each uploaded file independently.
    for index, upload_file in enumerate(files):

        original_filename = upload_file.filename or "unknown"

        # Determine the file extension.
        extension = Path(original_filename).suffix.lower()

        # Only Markdown ingestion is supported during this phase.
        if extension != ".md":

            # Close the upload stream because we are skipping this file.
            await upload_file.close()

            results.append({
                "filename": original_filename,
                "status": "unsupported_format",
                "message": "Only Markdown (.md) files are supported currently.",
            })

            continue

        # Track the saved file path.
        # If database processing fails, we can remove the original file.
        storage_path = None

        try:
            # Step 3: Get the permission IDs selected for this specific file.
            permission_ids = permission_data[index]["permission_ids"]

            # Convert permission IDs into their database records.
            selected_permissions = [
                permissions_by_id[permission_id]
                for permission_id in permission_ids
            ]

            # Step 4: Save the original uploaded Markdown file.
            storage_path = await save_original_document(upload_file)

            # Step 5: Read the saved Markdown through the storage service.
            markdown_content = read_original_document(storage_path)

            # Step 6: Ingest the Markdown document.
            #
            # This creates:
            # - Document database record.
            # - Document chunks.
            # - Chunk embeddings.
            #
            # ingest_document() uses flush(), not commit().
            # This service controls the transaction.
            document = await ingest_document(
                db=db,
                title=Path(original_filename).stem,
                original_filename=original_filename,
                markdown_content=markdown_content,
                uploaded_by=current_user.user_id,
                storage_path=storage_path,
            )

            # Step 7: Create permission assignments for this document.
            #
            # Each DocumentPermission record connects one document
            # to one permission.
            document_permission_records = [
                DocumentPermission(
                    document_id=document.document_id,
                    permission_id=permission.permission_id,
                )
                for permission in selected_permissions
            ]

            db.add_all(document_permission_records)

            # Step 8: Commit everything together:
            # - Document record.
            # - Document chunks.
            # - Document permission assignments.
            await db.commit()

            results.append({
                "filename": original_filename,
                "storage_path": storage_path,
                "document_id": document.document_id,
                "permission_ids": permission_ids,
                "status": "ingested",
            })

        except ValueError as error:

            # Roll back any uncommitted database changes for this file.
            await db.rollback()

            # Remove the original file if it was already saved.
            if storage_path:
                try:
                    delete_original_document(storage_path)
                except OSError:
                    pass

            results.append({
                "filename": original_filename,
                "status": "failed",
                "error": str(error),
            })

        except Exception:

            # Roll back the current file's database transaction.
            await db.rollback()

            # Remove the original file if it was already saved.
            if storage_path:
                try:
                    delete_original_document(storage_path)
                except OSError:
                    pass

            # Do not expose internal exception details to API clients.
            results.append({
                "filename": original_filename,
                "status": "failed",
                "error": (
                    "An unexpected error occurred while processing "
                    "the document."
                ),
            })

    # Step 9: Return a summary of the upload operation.
    return {
        "total_files": len(files),

        # Count successfully ingested documents.
        "ingested_files": sum(
            result["status"] == "ingested"
            for result in results
        ),

        # Count unsupported file formats.
        "unsupported_files": sum(
            result["status"] == "unsupported_format"
            for result in results
        ),

        # Count failed uploads.
        "failed_files": sum(
            result["status"] == "failed"
            for result in results
        ),

        # Include individual results for every uploaded file.
        "results": results,
    }
