
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from research_agent.core.persistence.base import Base


class EvidenceOccurrenceRecord(Base):
    __tablename__ = "evidence_occurrences"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    evidence_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidences.id", ondelete="CASCADE"),
        nullable=False,
    )

    quoted_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    page_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    section: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    paragraph_index: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    start_offset: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    end_offset: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    __table_args__ = (
        Index(
            "ix_evidence_occurrences_evidence_id",
            "evidence_id",
        ),
        CheckConstraint(
            "length(quoted_text) > 0",
            name="ck_evidence_occurrences_quote_not_empty",
        ),
        CheckConstraint(
            "page_number IS NULL OR page_number >= 1",
            name="ck_evidence_occurrences_page_positive",
        ),
        CheckConstraint(
            "paragraph_index IS NULL OR paragraph_index >= 0",
            name="ck_evidence_occurrences_paragraph_non_negative",
        ),
        CheckConstraint(
            """
            (
                start_offset IS NULL
                AND end_offset IS NULL
            )
            OR
            (
                start_offset IS NOT NULL
                AND end_offset IS NOT NULL
                AND start_offset >= 0
                AND end_offset > start_offset
            )
            """,
            name="ck_evidence_occurrences_offsets_valid",
        ),
    )

