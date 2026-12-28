"""Add demo users and company documents, with permissions, for local testing.

    uv run python -m scripts.seed_demo --password <password for the demo accounts>
    uv run python -m scripts.seed_demo --documents-only

Safe to run again: it skips what exists and restores the demo permissions.
See scripts/README.md for the accounts and questions to try.
"""

import argparse
import asyncio
from pathlib import Path

from sqlalchemy import select

import app.models  # noqa: F401  (registers every model)
from app.core.config import settings
from app.core.security import hash_password
from app.crud.permission import get_permission_by_key
from app.crud.role import get_role_by_title
from app.crud.user import create_user, get_user_by_email, get_user_count
from app.crud.user_permission import create_user_permission
from app.db.database import AsyncSessionLocal, engine
from app.db.seed import seed_permissions, seed_roles
from app.models.document import Document
from app.models.document_permission import DocumentPermission
from app.models.user import User
from app.rag.ingestion.ingest_document import ingest_document
from app.schemas.user import InitialAdminSetup
from app.services.user_service import create_initial_admin

DATA_DIR = Path(__file__).parent / "demo_data"

GENERAL = "view_general_docs"
HR = "view_hr_docs"
SALARY = "view_salary_info"
CREDENTIALS = "view_credentials"

ADMIN_EMAIL = "admin@example.com"

# (name, email, role, permissions)
USERS = [
    ("Demo Employee", "employee@example.com", "Employee", [GENERAL]),
    ("Demo HR Officer", "hr@example.com", "HR", [GENERAL, HR, SALARY]),
    ("Demo HR Assistant", "hr.assistant@example.com", "HR", [GENERAL, HR]),
    ("Demo Manager", "manager@example.com", "Manager", [GENERAL, SALARY]),
    (
        "Demo IT Admin",
        "it@example.com",
        "Admin",
        [GENERAL, CREDENTIALS, "manage_documents", "manage_users", "manage_permissions"],
    ),
    ("Demo New Starter", "newstarter@example.com", "Employee", []),
]

# (file, title, permissions). A reader needs every permission listed.
# An empty list means only the super admin can find the document.
DOCUMENTS = [
    ("leave-policy.md", "Leave Policy", [GENERAL]),
    ("remote-work-policy.md", "Remote and Hybrid Work Policy", [GENERAL]),
    ("expenses-and-travel-policy.md", "Expenses and Travel Policy", [GENERAL]),
    ("code-of-conduct.md", "Code of Conduct", [GENERAL]),
    ("it-security-policy.md", "IT and Information Security Policy", [GENERAL]),
    ("benefits-guide.md", "Employee Benefits Guide", [GENERAL]),
    ("hr-recruitment-and-onboarding.md", "Recruitment and Onboarding Procedure", [HR]),
    ("hr-disciplinary-and-grievance.md", "Disciplinary and Grievance Procedure", [HR]),
    ("salary-bands.md", "Salary Bands 2026", [SALARY]),
    ("payroll-and-bonus-procedure.md", "Payroll and Bonus Procedure", [HR, SALARY]),
    ("system-credentials-register.md", "System Credentials Register", [CREDENTIALS]),
    ("draft-office-relocation-plan.md", "Draft: Office Relocation Plan", []),
]


async def permission_id(db, key: str) -> int:
    permission = await get_permission_by_key(db, key)
    if permission is None:
        raise SystemExit(f"Permission '{key}' is missing or deleted.")
    return permission.permission_id


async def get_super_admin(db, password: str | None) -> User:
    """Return the super admin, creating one on an empty database if a password is given."""
    if await get_user_count(db) == 0:
        if password is None:
            raise SystemExit(
                "No super admin yet. Create one at /setup first, or run without --documents-only."
            )
        print(f"  created  {ADMIN_EMAIL} (super admin)")
        return await create_initial_admin(
            db,
            InitialAdminSetup(
                user_name="Demo Admin",
                user_email=ADMIN_EMAIL,
                password=password,
                setup_secret=settings.INITIAL_ADMIN_SETUP_SECRET,
            ),
        )

    result = await db.execute(
        select(User).where(User.is_super_admin.is_(True), User.deleted_at.is_(None))
    )
    admin = result.scalar_one_or_none()
    if admin is None:
        raise SystemExit("This database has users but no super admin.")
    print(f"  exists   {admin.user_email} (super admin)")
    return admin


async def seed_users(db, password: str) -> None:
    for name, email, role_title, keys in USERS:
        user = await get_user_by_email(db, email)
        status = "exists "
        if user is None:
            role = await get_role_by_title(db, role_title)
            if role is None:
                raise SystemExit(f"Role '{role_title}' is missing or deleted.")
            user = await create_user(db, name, email, hash_password(password), role.role_id)
            status = "created"
        for key in keys:
            await create_user_permission(db, user.user_id, await permission_id(db, key), True)
        await db.commit()
        print(f"  {status}  {email}")


async def seed_documents(db, admin_id: int) -> None:
    storage_dir = settings.DOCUMENT_STORAGE_PATH / "demo"
    storage_dir.mkdir(parents=True, exist_ok=True)

    for filename, title, keys in DOCUMENTS:
        # The demo/ storage path marks documents created by this script.
        storage_path = f"demo/{filename}"
        result = await db.execute(
            select(Document).where(
                Document.storage_path == storage_path, Document.deleted_at.is_(None)
            )
        )
        document = result.scalars().first()
        status = "exists "
        if document is None:
            content = (DATA_DIR / filename).read_text(encoding="utf-8")
            (storage_dir / filename).write_text(content, encoding="utf-8")
            document = await ingest_document(
                db=db,
                title=title,
                original_filename=filename,
                markdown_content=content,
                uploaded_by=admin_id,
                storage_path=storage_path,
            )
            status = "created"

        for key in keys:
            link_id = (document.document_id, await permission_id(db, key))
            link = await db.get(DocumentPermission, link_id)
            if link is None:
                db.add(DocumentPermission(document_id=link_id[0], permission_id=link_id[1]))
            else:
                link.deleted_at = None
        await db.commit()
        print(f"  {status}  {filename}  [{', '.join(keys) or 'super admin only'}]")


async def main(password: str | None) -> None:
    """Seed users and documents, or only documents when password is None."""
    engine.sync_engine.echo = False
    print(f"Database: {engine.url.host}/{engine.url.database}")
    try:
        await seed_roles()
        await seed_permissions()
        async with AsyncSessionLocal() as db:
            print("Users")
            admin = await get_super_admin(db, password)
            if password is not None:
                await seed_users(db, password)
            print("Documents")
            await seed_documents(db, admin.user_id)
    finally:
        await engine.dispose()
    print("Done.")
    if password is not None:
        print("Existing accounts keep their current passwords.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Add demo data. Use only on a test database.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--password", help="Password for new demo accounts")
    mode.add_argument(
        "--documents-only",
        action="store_true",
        help="Add the documents without creating any accounts",
    )
    args = parser.parse_args()
    if args.password is not None and len(args.password) < 8:
        parser.error("--password must be at least 8 characters")
    asyncio.run(main(args.password))
