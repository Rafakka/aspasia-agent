
from uuid import uuid4

from research_agent.core.models.evidence import (
    Evidence,
    EvidenceOccurrence,
    EvidenceType,
)
from research_agent.core.persistence.repositories.evidence_repository import (
    EvidenceRepository,
)
from research_agent.core.persistence.repositories.evidence_occurrence_repository import (
    EvidenceOccurrenceRepository,
)

from test_evidence_repository import create_resource


def create_evidence(session):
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

    return evidence


def test_add_and_get_occurrence(session):
    evidence = create_evidence(session)

    occurrence = EvidenceOccurrence(
        id=uuid4(),
        evidence_id=evidence.id,
        quoted_text="An increase in public spending.",
        page_number=2,
        section="Results",
        paragraph_index=4,
        start_offset=120,
        end_offset=153,
    )

    repository = EvidenceOccurrenceRepository(session)

    repository.add(occurrence)
    session.commit()

    saved_occurrence = repository.get_by_id(occurrence.id)

    assert saved_occurrence is not None
    assert saved_occurrence.id == occurrence.id
    assert saved_occurrence.evidence_id == evidence.id
    assert saved_occurrence.quoted_text == occurrence.quoted_text
    assert saved_occurrence.page_number == 2
    assert saved_occurrence.section == "Results"
    assert saved_occurrence.paragraph_index == 4
    assert saved_occurrence.start_offset == 120
    assert saved_occurrence.end_offset == 153


def test_get_occurrence_returns_none_when_not_found(session):
    repository = EvidenceOccurrenceRepository(session)

    result = repository.get_by_id(uuid4())

    assert result is None


def test_get_occurrences_by_evidence_id(session):
    evidence = create_evidence(session)

    occurrence_1 = EvidenceOccurrence(
        evidence_id=evidence.id,
        quoted_text="An increase in public spending.",
        page_number=2,
    )

    occurrence_2 = EvidenceOccurrence(
        evidence_id=evidence.id,
        quoted_text="Public spending increased.",
        page_number=5,
    )

    repository = EvidenceOccurrenceRepository(session)

    repository.add(occurrence_1)
    repository.add(occurrence_2)
    session.commit()

    results = repository.get_by_evidence_id(evidence.id)

    assert len(results) == 2
    assert all(item.evidence_id == evidence.id for item in results)
    assert {item.id for item in results} == {
        occurrence_1.id,
        occurrence_2.id,
    }


def test_get_occurrences_by_evidence_id_returns_empty_list(session):
    evidence = create_evidence(session)

    repository = EvidenceOccurrenceRepository(session)

    results = repository.get_by_evidence_id(evidence.id)

    assert results == []
