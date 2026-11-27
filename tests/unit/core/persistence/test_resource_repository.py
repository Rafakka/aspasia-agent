
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from research_agent.core.models.resource import Resource, ResourceType
from research_agent.core.persistence.base import Base
from research_agent.core.persistence.models.source import SourceRecord
from research_agent.core.persistence.models.verified_source import (
    VerifiedSourceRecord,
)
from research_agent.core.persistence.models.resource import ResourceRecord
from research_agent.core.persistence.repositories.resource_repository import (
    ResourceRepository,
)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


def test_add_and_get_resource(session):
    resource = Resource(
        url="https://example.com/article",
        resource_type=ResourceType.HTML,
        mime_type="text/html",
    )

    repository = ResourceRepository(session)

    repository.add(resource)
    session.commit()

    result = repository.get_by_id(resource.id)

    assert result is not None
    assert result.id == resource.id
    assert result.url == resource.url
    assert result.resource_type == resource.resource_type
    assert result.mime_type == resource.mime_type


def test_get_resource_returns_none_when_not_found(session):
    repository = ResourceRepository(session)

    result = repository.get_by_id(uuid4())

    assert result is None

