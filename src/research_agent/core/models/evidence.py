
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, ConfigDict, model_validator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EvidenceType(StrEnum):
    DOCUMENTED_FACT = "documented_fact"
    DATE = "date"
    CLAIM = "claim"


class Evidence(BaseModel):
    """
    Represents an atomic piece of information extracted from a resource.
    """

    model_config = ConfigDict(extra="forbid")

    id: UUID = Field(default_factory=uuid4)
    resource_id: UUID

    evidence_type: EvidenceType
    content: str = Field(min_length=1)

    created_at: datetime = Field(default_factory=utc_now)


class EvidenceOccurrence(BaseModel):
    """
    Represents a specific occurrence of an evidence within a resource.
    Preserves the original text and its location for traceability and citations.
    """

    model_config = ConfigDict(extra="forbid")

    id: UUID = Field(default_factory=uuid4)
    evidence_id: UUID

    quoted_text: str = Field(min_length=1)

    # Physical PDF page number, starting at 1.
    page_number: int | None = Field(default=None, ge=1)

    # Section title or heading.
    section: str | None = None

    # Paragraph index in extracted text, starting at 0.
    paragraph_index: int | None = Field(default=None, ge=0)

    # Character offsets in the canonical extracted text.
    # Start is inclusive; end is exclusive.
    start_offset: int | None = Field(default=None, ge=0)
    end_offset: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_offsets(self):
        if (self.start_offset is None) != (self.end_offset is None):
            raise ValueError(
                "start_offset and end_offset must be provided together."
            )

        if (
            self.start_offset is not None
            and self.end_offset is not None
            and self.end_offset <= self.start_offset
        ):
            raise ValueError(
                "end_offset must be greater than start_offset."
            )

        return self


