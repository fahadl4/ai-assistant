
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import settings


# File extensions accepted by the storage layer.
ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".pptx",
    ".md",
}

# Read uploaded files in 1 MB blocks to avoid loading large files into memory.
CHUNK_SIZE = 1024 * 1024


async def save_original_document(upload_file: UploadFile) -> str:
    """
    Save an uploaded original document to local storage.

    Returns:
        Relative storage path of the saved file.
    """

    # Step 1: Validate the uploaded file extension.
    extension = Path(upload_file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported document file type.")

    # Step 2: Calculate the maximum permitted file size in bytes.
    max_file_size = settings.MAX_DOCUMENT_SIZE_MB * 1024 * 1024

    # Step 3: Generate a unique filename to prevent collisions.
    unique_filename = f"{uuid4().hex}{extension}"

    # Step 4: Create the original-document storage directory.
    storage_directory = settings.DOCUMENT_STORAGE_PATH / "original"
    storage_directory.mkdir(parents=True, exist_ok=True)

    destination = storage_directory / unique_filename

    total_size = 0

    try:
        # Open the destination exclusively so existing files aren't overwritten.
        with destination.open("xb") as file:

            while True:
                # Read the uploaded file in manageable blocks.
                content = await upload_file.read(CHUNK_SIZE)

                if not content:
                    break

                total_size += len(content)

                # Reject the upload if it exceeds the configured size limit.
                if total_size > max_file_size:
                    raise ValueError(
                        f"File exceeds the maximum size of "
                        f"{settings.MAX_DOCUMENT_SIZE_MB} MB."
                    )

                file.write(content)

    except Exception:
        # Remove incomplete files if saving fails.
        destination.unlink(missing_ok=True)
        raise

    finally:
        # Always close the uploaded file stream.
        await upload_file.close()

    # Return a relative path so the storage root can be configured independently.
    return (Path("original") / unique_filename).as_posix()


def read_original_document(storage_path: str) -> str:
    """
    Read an original Markdown document from storage.

    Returns:
        Markdown content as a string.
    """

    # Resolve and validate the path before accessing the file.
    full_path = _get_original_document_path(storage_path)

    return full_path.read_text(encoding="utf-8")


def delete_original_document(storage_path: str) -> None:
    """
    Delete an original document from storage.

    Used when database ingestion fails or an original document
    is intentionally removed.
    """

    full_path = _get_original_document_path(storage_path)

    # Remove the file if it exists.
    full_path.unlink(missing_ok=True)


def _get_original_document_path(storage_path: str) -> Path:
    """
    Resolve a storage path and ensure it stays inside the original directory.

    This prevents paths from accessing files outside document storage.
    """

    original_directory = (
        settings.DOCUMENT_STORAGE_PATH / "original"
    ).resolve()

    full_path = (
        settings.DOCUMENT_STORAGE_PATH / storage_path
    ).resolve()

    # Reject the directory itself and paths outside it.
    if (
        full_path == original_directory
        or original_directory not in full_path.parents
    ):
        raise ValueError("Invalid document storage path.")

    return full_path
