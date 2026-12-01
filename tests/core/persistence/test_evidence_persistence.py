from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from research_agent.core.persistence.models.resource import ResourceRecord
from research_agent.core.persistence.models.evidence import EvidenceRecord
from research_agent.core.persistence.models.evidence_occurrence import (
    EvidenceOccurrenceRecord,
)

def create_resource(session):
    resource = ResourceRecord(
        id=uuid4(),
        source_id=None,
        url="https://example.com/report",
        resource_type="pdf",
        mime_type="application/pdf",
        content_hash=None,
        storage_path=None,
        acquired_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )

    session.add(resource)
    session.flush()

    return resource

def test_create_evidence_linked_to_resource(session):
    resource = create_resource(session)

    evidence = EvidenceRecord(
        id=uuid4(),
        resource_id=resource.id,
        evidence_type="documented_fact",
        content="The report identifies an increase in public spending.",
        created_at=datetime.now(timezone.utc),
    )

    session.add(evidence)
    session.commit()

    saved_evidence = session.get(EvidenceRecord, evidence.id)

    assert saved_evidence is not None
    assert saved_evidence.resource_id == resource.id
    assert saved_evidence.evidence_type == "documented_fact"

def test_create_multiple_occurrences_for_same_evidence(session):
    resource = create_resource(session)

    evidence = EvidenceRecord(
        id=uuid4(),
        resource_id=resource.id,
        evidence_type="claim",
        content="The government claims that the policy reduced costs.",
        created_at=datetime.now(timezone.utc),
    )

    session.add(evidence)
    session.flush()

    occurrence_1 = EvidenceOccurrenceRecord(
        id=uuid4(),
        evidence_id=evidence.id,
        quoted_text="The policy reduced costs.",
        page_number=2,
        section="Results",
        paragraph_index=4,
        start_offset=120,
        end_offset=146,
    )

    occurrence_2 = EvidenceOccurrenceRecord(
        id=uuid4(),
        evidence_id=evidence.id,
        quoted_text="Reduced costs were observed.",
        page_number=5,
        section="Conclusion",
        paragraph_index=1,
        start_offset=430,
        end_offset=460,
    )

    session.add_all([occurrence_1, occurrence_2])
    session.commit()

    occurrences = (
        session.query(EvidenceOccurrenceRecord)
        .filter_by(evidence_id=evidence.id)
        .all()
    )

    assert len(occurrences) == 2
    assert all(item.evidence_id == evidence.id for item in occurrences)

def test_evidence_rejects_nonexistent_resource(session):
    evidence = EvidenceRecord(
        id=uuid4(),
        resource_id=uuid4(),
        evidence_type="documented_fact",
        content="This evidence references a missing resource.",
        created_at=datetime.now(timezone.utc),
    )

    session.add(evidence)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

@pytest.mark.parametrize(
    ("start_offset", "end_offset"),
    [
        (None, 10),
        (10, None),
        (20, 10),
        (-1, 10),
    ],
)

def test_occurrence_rejects_invalid_offsets(
    session,
    start_offset,
    end_offset,
):
    resource = create_resource(session)

    evidence = EvidenceRecord(
        id=uuid4(),
        resource_id=resource.id,
        evidence_type="documented_fact",
        content="A documented fact.",
        created_at=datetime.now(timezone.utc),
    )

    session.add(evidence)
    session.flush()

    occurrence = EvidenceOccurrenceRecord(
        id=uuid4(),
        evidence_id=evidence.id,
        quoted_text="A documented fact.",
        start_offset=start_offset,
        end_offset=end_offset,
    )

    session.add(occurrence)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

def test_occurrence_rejects_nonexistent_evidence(session):
    occurrence = EvidenceOccurrenceRecord(
        id=uuid4(),
        evidence_id=uuid4(),
        quoted_text="A quotation without a parent evidence.",
    )

    session.add(occurrence)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()

