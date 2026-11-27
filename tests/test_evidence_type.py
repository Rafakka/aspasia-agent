
from uuid import uuid4

import pytest
from pydantic import ValidationError

from research_agent.core.models.evidence import (
    Evidence,
    EvidenceOccurrence,
    EvidenceType,
)


def test_evidence_creation():
    evidence = Evidence(
        resource_id=uuid4(),
        evidence_type=EvidenceType.DOCUMENTED_FACT,
        content="The program reached 20 municipalities.",
    )

    assert evidence.id is not None
    assert evidence.resource_id is not None
    assert evidence.evidence_type == EvidenceType.DOCUMENTED_FACT


def test_evidence_requires_resource_id():
    with pytest.raises(ValidationError) as exc_info:
        Evidence(
            evidence_type=EvidenceType.DATE,
            content="The program started in 2018.",
        )

    assert "resource_id" in str(exc_info.value)
def test_evidence_rejects_empty_content():
    with pytest.raises(ValidationError):
        Evidence(
            resource_id=uuid4(),
            evidence_type=EvidenceType.CLAIM,
            content="",
        )


def test_occurrence_creation():
    occurrence = EvidenceOccurrence(
        evidence_id=uuid4(),
        quoted_text="The program reached 20 municipalities.",
        page_number=12,
        paragraph_index=4,
        start_offset=100,
        end_offset=140,
    )

    assert occurrence.id is not None
    assert occurrence.page_number == 12


def test_occurrence_requires_evidence_id():
    with pytest.raises(ValidationError):
        EvidenceOccurrence(
            quoted_text="Original document text."
        )


def test_occurrence_requires_both_offsets():
    with pytest.raises(ValidationError):
        EvidenceOccurrence(
            evidence_id=uuid4(),
            quoted_text="Original text.",
            start_offset=10,
        )


def test_occurrence_rejects_negative_offsets():
    with pytest.raises(ValidationError):
        EvidenceOccurrence(
            evidence_id=uuid4(),
            quoted_text="Original text.",
            start_offset=-1,
            end_offset=10,
        )


def test_occurrence_rejects_invalid_offset_order():
    with pytest.raises(ValidationError):
        EvidenceOccurrence(
            evidence_id=uuid4(),
            quoted_text="Original text.",
            start_offset=20,
            end_offset=10,
        )


def test_occurrence_rejects_invalid_page():
    with pytest.raises(ValidationError):
        EvidenceOccurrence(
            evidence_id=uuid4(),
            quoted_text="Original text.",
            page_number=0,
        )

