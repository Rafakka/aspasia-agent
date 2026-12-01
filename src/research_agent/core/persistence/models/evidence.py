
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from research_agent.core.persistence.base import Base


class EvidenceRecord(Base):
    __tablename__ = "evidences"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    resource_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resources.id", ondelete="CASCADE"),
        nullable=False,
    )

    evidence_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_evidences_resource_id", "resource_id"),
        CheckConstraint(
            "length(content) > 0",
            name="ck_evidences_content_not_empty",
        ),
        CheckConstraint(
            "evidence_type IN "
            "('documented_fact', 'date', 'claim')",
            name="ck_evidences_type_valid",
        ),
    )

