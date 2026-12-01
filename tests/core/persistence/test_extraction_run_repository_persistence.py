

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from research_agent.core.models.extraction_run import (
    ExtractionRun,
    ExtractionStatus,
)
from research_agent.core.models.resource import Resource, ResourceType
from research_agent.core.persistence.models.extraction_run import (
    ExtractionRunRecord,
)
from research_agent.core.persistence.models.resource import ResourceRecord
from research_agent.core.persistence.repositories.extraction_run_repository import (
    ExtractionRunRepository,
)
from research_agent.core.persistence.repositories.resource_repository import (
    ResourceRepository,
)


def create_resource(session):
    resource = Resource(
        id=uuid4(),
        url="https://example.com/report",
        resource_type=ResourceType.PDF,
        mime_type="application/pdf",
        created_at=datetime.now(timezone.utc),
    )

    repository = ResourceRepository(session)
    repository.add(resource)
    session.commit()

    return resource


def test_add_and_get_extraction_run(session):
    resource = create_resource(session)

    run = ExtractionRun(resource_id=resource.id)

    repository = ExtractionRunRepository(session)
    repository.add(run)
    session.commit()

    saved_run = repository.get_by_id(run.id)

    assert saved_run is not None
    assert saved_run.id == run.id
    assert saved_run.resource_id == resource.id
    assert saved_run.status == ExtractionStatus.RUNNING
    assert saved_run.finished_at is None


def test_get_extraction_run_returns_none_when_not_found(session):
    repository = ExtractionRunRepository(session)

    result = repository.get_by_id(uuid4())

    assert result is None


def test_get_extraction_runs_by_resource_id(session):
    resource = create_resource(session)

    repository = ExtractionRunRepository(session)

    run_1 = ExtractionRun(
        resource_id=resource.id,
        started_at=datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
    )

    run_2 = ExtractionRun(
        resource_id=resource.id,
        started_at=datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc),
    )

    repository.add(run_1)
    repository.add(run_2)
    session.commit()

    results = repository.get_by_resource_id(resource.id)

    assert len(results) == 2
    assert results[0].id == run_2.id
    assert results[1].id == run_1.id


def test_get_extraction_runs_returns_empty_list(session):
    resource = create_resource(session)

    repository = ExtractionRunRepository(session)

    results = repository.get_by_resource_id(resource.id)

    assert results == []


def test_update_extraction_run_status(session):
    resource = create_resource(session)

    run = ExtractionRun(resource_id=resource.id)

    repository = ExtractionRunRepository(session)
    repository.add(run)
    session.commit()

    finished_at = run.started_at + timedelta(minutes=5)

    run.status = ExtractionStatus.COMPLETED
    run.finished_at = finished_at

    repository.update(run)
    session.commit()

    updated_run = repository.get_by_id(run.id)

    assert updated_run is not None
    assert updated_run.status == ExtractionStatus.COMPLETED
    assert updated_run.finished_at == finished_at


def test_update_nonexistent_extraction_run_returns_none(session):
    repository = ExtractionRunRepository(session)

    run = ExtractionRun(resource_id=uuid4())

    result = repository.update(run)

    assert result is None


def test_database_rejects_invalid_status(session):
    resource = create_resource(session)

    record = ExtractionRunRecord(
        id=uuid4(),
        resource_id=resource.id,
        status="unknown",
        started_at=datetime.now(timezone.utc),
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_database_rejects_finished_at_before_started_at(session):
    resource = create_resource(session)

    started_at = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    finished_at = started_at - timedelta(minutes=1)

    record = ExtractionRunRecord(
        id=uuid4(),
        resource_id=resource.id,
        status="completed",
        started_at=started_at,
        finished_at=finished_at,
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_resource_deletion_is_restricted_when_extraction_runs_exist(session):
    resource = create_resource(session)

    repository = ExtractionRunRepository(session)
    run = ExtractionRun(resource_id=resource.id)

    repository.add(run)
    session.commit()

    resource_record = session.get(ResourceRecord, resource.id)
    session.delete(resource_record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

