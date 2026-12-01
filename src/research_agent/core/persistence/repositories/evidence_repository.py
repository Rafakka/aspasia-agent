
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from research_agent.core.models.evidence import Evidence
from research_agent.core.persistence.models.evidence import EvidenceRecord


class EvidenceRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, evidence: Evidence) -> Evidence:
        record = EvidenceRecord(
            id=evidence.id,
            resource_id=evidence.resource_id,
            evidence_type=evidence.evidence_type.value,
            content=evidence.content,
            created_at=evidence.created_at,
        )

        self.session.add(record)
        return evidence

    def get_by_id(self, evidence_id: UUID) -> Evidence | None:
        statement = select(EvidenceRecord).where(
            EvidenceRecord.id == evidence_id
        )

        record = self.session.scalar(statement)

        if record is None:
            return None

        return Evidence(
            id=record.id,
            resource_id=record.resource_id,
            evidence_type=record.evidence_type,
            content=record.content,
            created_at=record.created_at,
        )

    def get_by_resource_id(self, resource_id: UUID) -> list[Evidence]:
        statement = select(EvidenceRecord).where(
            EvidenceRecord.resource_id == resource_id
        )

        records = self.session.scalars(statement).all()

        return [
            Evidence(
                id=record.id,
                resource_id=record.resource_id,
                evidence_type=record.evidence_type,
                content=record.content,
                created_at=record.created_at,
            )
            for record in records
        ]

