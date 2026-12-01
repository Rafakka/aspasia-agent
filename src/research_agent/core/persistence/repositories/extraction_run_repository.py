
from uuid import UUID

from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from research_agent.core.models.extraction_run import ExtractionRun
from research_agent.core.persistence.models.extraction_run import (
    ExtractionRunRecord,
)


class ExtractionRunRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, extraction_run: ExtractionRun) -> ExtractionRun:
        record = ExtractionRunRecord(
            id=extraction_run.id,
            resource_id=extraction_run.resource_id,
            status=extraction_run.status.value,
            started_at=extraction_run.started_at,
            finished_at=extraction_run.finished_at,
            error_message=extraction_run.error_message,
        )

        self.session.add(record)
        return extraction_run

    def get_by_id(self, run_id: UUID) -> ExtractionRun | None:
        statement = select(ExtractionRunRecord).where(
            ExtractionRunRecord.id == run_id
        )

        record = self.session.scalar(statement)

        if record is None:
            return None

        return self._to_model(record)

    def get_by_resource_id(
        self,
        resource_id: UUID,
    ) -> list[ExtractionRun]:
        statement = (
            select(ExtractionRunRecord)
            .where(ExtractionRunRecord.resource_id == resource_id)
            .order_by(ExtractionRunRecord.started_at.desc())
        )

        records = self.session.scalars(statement).all()

        return [self._to_model(record) for record in records]

    def update(self, extraction_run: ExtractionRun) -> ExtractionRun | None:
        record = self.session.get(
            ExtractionRunRecord,
            extraction_run.id,
        )

        if record is None:
            return None

        record.status = extraction_run.status.value
        record.started_at = extraction_run.started_at
        record.finished_at = extraction_run.finished_at
        record.error_message = extraction_run.error_message

        return extraction_run

    @staticmethod
    def _to_model(record: ExtractionRunRecord) -> ExtractionRun:

        started_at = record.started_at
        finished_at = record.finished_at

        if started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=timezone.utc)

        if finished_at is not None and finished_at.tzinfo is None:
            finished_at = finished_at.replace(tzinfo=timezone.utc)

        return ExtractionRun(
            id=record.id,
            resource_id=record.resource_id,
            status=record.status,
            started_at=started_at,
            finished_at=finished_at,
            error_message=record.error_message,
        )
