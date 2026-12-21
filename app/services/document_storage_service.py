
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import settings

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".pptx",
    ".md",
}

CHUNK_SIZE = 1024 * 1024  # 1 MB


async def save_original_document(upload_file: UploadFile) -> str:
    # Validate the file extension.
    extension = Path(upload_file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported document file type.")

    # Calculate the maximum allowed size in bytes.
    max_file_size = settings.MAX_DOCUMENT_SIZE_MB * 1024 * 1024

    # Generate a unique filename.
    unique_filename = f"{uuid4().hex}{extension}"

    # Create the storage directory.
    storage_directory = settings.DOCUMENT_STORAGE_PATH / "original"
    storage_directory.mkdir(parents=True, exist_ok=True)

    destination = storage_directory / unique_filename

    total_size = 0

    try:
        # Open the destination exclusively to avoid overwriting.
        with destination.open("xb") as file:
            while True:
                content = await upload_file.read(CHUNK_SIZE)

                if not content:
                    break

                total_size += len(content)

                # Reject files exceeding the configured limit.
                if total_size > max_file_size:
                    raise ValueError(
                        f"File exceeds the maximum size of "
                        f"{settings.MAX_DOCUMENT_SIZE_MB} MB."
                    )

                file.write(content)

    except Exception:
        # Remove incomplete files after any failure.
        destination.unlink(missing_ok=True)
        raise

    finally:
        await upload_file.close()

    # Return the relative storage path.
    return (Path("original") / unique_filename).as_posix()
