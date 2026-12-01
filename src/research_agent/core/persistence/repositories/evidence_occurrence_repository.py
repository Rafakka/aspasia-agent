

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from research_agent.core.models.evidence import EvidenceOccurrence
from research_agent.core.persistence.models.evidence_occurrence import (
    EvidenceOccurrenceRecord,
)


class EvidenceOccurrenceRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, occurrence: EvidenceOccurrence) -> EvidenceOccurrence:
        record = EvidenceOccurrenceRecord(
            id=occurrence.id,
            evidence_id=occurrence.evidence_id,
            quoted_text=occurrence.quoted_text,
            page_number=occurrence.page_number,
            section=occurrence.section,
            paragraph_index=occurrence.paragraph_index,
            start_offset=occurrence.start_offset,
            end_offset=occurrence.end_offset,
        )

        self.session.add(record)
        return occurrence

    def get_by_id(
        self,
        occurrence_id: UUID,
    ) -> EvidenceOccurrence | None:
        statement = select(EvidenceOccurrenceRecord).where(
            EvidenceOccurrenceRecord.id == occurrence_id
        )

        record = self.session.scalar(statement)

        if record is None:
            return None

        return EvidenceOccurrence(
            id=record.id,
            evidence_id=record.evidence_id,
            quoted_text=record.quoted_text,
            page_number=record.page_number,
            section=record.section,
            paragraph_index=record.paragraph_index,
            start_offset=record.start_offset,
            end_offset=record.end_offset,
        )

    def get_by_evidence_id(
        self,
        evidence_id: UUID,
    ) -> list[EvidenceOccurrence]:
        statement = select(EvidenceOccurrenceRecord).where(
            EvidenceOccurrenceRecord.evidence_id == evidence_id
        )

        records = self.session.scalars(statement).all()

        return [
            EvidenceOccurrence(
                id=record.id,
                evidence_id=record.evidence_id,
                quoted_text=record.quoted_text,
                page_number=record.page_number,
                section=record.section,
                paragraph_index=record.paragraph_index,
                start_offset=record.start_offset,
                end_offset=record.end_offset,
            )
            for record in records
        ]

