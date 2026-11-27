
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from research_agent.core.models.resource import Resource
from research_agent.core.persistence.models.resource import ResourceRecord


class ResourceRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, resource: Resource) -> Resource:
        record = ResourceRecord(
            id=resource.id,
            source_id=resource.source_id,
            url=resource.url,
            resource_type=resource.resource_type.value,
            mime_type=resource.mime_type,
            content_hash=resource.content_hash,
            storage_path=resource.storage_path,
            acquired_at=resource.acquired_at,
            created_at=resource.created_at,
        )

        self.session.add(record)
        return resource

    def get_by_id(self, resource_id: UUID) -> Resource | None:
        statement = select(ResourceRecord).where(
            ResourceRecord.id == resource_id
        )

        record = self.session.scalar(statement)

        if record is None:
            return None

        return Resource(
            id=record.id,
            source_id=record.source_id,
            url=record.url,
            resource_type=record.resource_type,
            mime_type=record.mime_type,
            content_hash=record.content_hash,
            storage_path=record.storage_path,
            acquired_at=record.acquired_at,
            created_at=record.created_at,
        )

