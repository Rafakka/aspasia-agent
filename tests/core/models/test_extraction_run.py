

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from research_agent.core.models.extraction_run import (
    ExtractionRun,
    ExtractionStatus,
)


def test_extraction_run_default_values():
    resource_id = uuid4()

    run = ExtractionRun(resource_id=resource_id)

    assert run.resource_id == resource_id
    assert run.status == ExtractionStatus.RUNNING
    assert run.id is not None
    assert run.started_at is not None
    assert run.finished_at is None
    assert run.error_message is None


def test_extraction_run_accepts_explicit_values():
    resource_id = uuid4()
    started_at = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    finished_at = datetime(2026, 12, 1, 10, 5, tzinfo=timezone.utc)

    run = ExtractionRun(
        resource_id=resource_id,
        status=ExtractionStatus.COMPLETED,
        started_at=started_at,
        finished_at=finished_at,
    )

    assert run.status == ExtractionStatus.COMPLETED
    assert run.started_at == started_at
    assert run.finished_at == finished_at


def test_extraction_run_accepts_failure_information():
    run = ExtractionRun(
        resource_id=uuid4(),
        status=ExtractionStatus.FAILED,
        error_message="PDF extraction failed.",
    )

    assert run.status == ExtractionStatus.FAILED
    assert run.error_message == "PDF extraction failed."


def test_extraction_run_requires_resource_id():
    with pytest.raises(ValidationError):
        ExtractionRun()


def test_extraction_run_rejects_invalid_status():
    with pytest.raises(ValidationError):
        ExtractionRun(
            resource_id=uuid4(),
            status="unknown",
        )


def test_extraction_run_rejects_extra_fields():
    with pytest.raises(ValidationError):
        ExtractionRun(
            resource_id=uuid4(),
            unexpected_field="invalid",
        )

