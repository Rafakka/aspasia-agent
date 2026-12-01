from datetime import datetime, timezone
from uuid import uuid4

from research_agent.core.models.evidence import Evidence, EvidenceType
from research_agent.core.models.resource import Resource, ResourceType
from research_agent.core.persistence.repositories.evidence_repository import (
    EvidenceRepository,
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


def test_add_and_get_evidence(session):
    resource = create_resource(session)

    evidence = Evidence(
        id=uuid4(),
        resource_id=resource.id,
        evidence_type=EvidenceType.DOCUMENTED_FACT,
        content="The report identifies an increase in public spending.",
    )

    repository = EvidenceRepository(session)

    repository.add(evidence)
    session.commit()

    saved_evidence = repository.get_by_id(evidence.id)

    assert saved_evidence is not None
    assert saved_evidence.id == evidence.id
    assert saved_evidence.resource_id == resource.id
    assert saved_evidence.evidence_type == EvidenceType.DOCUMENTED_FACT
    assert saved_evidence.content == evidence.content


def test_get_evidence_returns_none_when_not_found(session):
    repository = EvidenceRepository(session)

    result = repository.get_by_id(uuid4())

    assert result is None


def test_get_evidence_by_resource_id(session):
    resource = create_resource(session)

    evidence_1 = Evidence(
        resource_id=resource.id,
        evidence_type=EvidenceType.DOCUMENTED_FACT,
        content="The first documented fact.",
    )

    evidence_2 = Evidence(
        resource_id=resource.id,
        evidence_type=EvidenceType.CLAIM,
        content="The second claim.",
    )

    repository = EvidenceRepository(session)

    repository.add(evidence_1)
    repository.add(evidence_2)
    session.commit()

    results = repository.get_by_resource_id(resource.id)

    assert len(results) == 2
    assert all(item.resource_id == resource.id for item in results)
    assert {item.id for item in results} == {
        evidence_1.id,
        evidence_2.id,
    }


def test_get_evidence_by_resource_id_returns_empty_list(session):
    resource = create_resource(session)

    repository = EvidenceRepository(session)

    results = repository.get_by_resource_id(resource.id)

    assert results == []
