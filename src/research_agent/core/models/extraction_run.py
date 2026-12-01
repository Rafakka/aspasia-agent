
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ExtractionStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ExtractionRun(BaseModel):
    """
    Represents one execution of the extraction process
    for a single resource.
    """

    model_config = ConfigDict(extra="forbid")

    id: UUID = Field(default_factory=uuid4)
    resource_id: UUID

    status: ExtractionStatus = ExtractionStatus.RUNNING

    started_at: datetime = Field(default_factory=utc_now)
    finished_at: datetime | None = None

    error_message: str | None = None

