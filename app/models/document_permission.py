from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, PrimaryKeyConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.models.document import Document
    from app.models.permission import Permission


class DocumentPermission(Base):
    __tablename__ = "document_permissions"

    __table_args__ = (
        PrimaryKeyConstraint("document_id", "permission_id"),
        Index(
            "ix_document_permissions_document_id",
            "document_id",
        ),
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.document_id"),
        nullable=False
    )

    permission_id: Mapped[int] = mapped_column(
        ForeignKey("permissions.permission_id"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    document: Mapped["Document"] = relationship(
        back_populates="document_permissions"
    )

    permission: Mapped["Permission"] = relationship(
        back_populates="document_permissions"
    )