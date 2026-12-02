from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from research_agent.application.ports.verified_source_reader import (
    VerifiedSourceReader,
)
from research_agent.core.persistence.models.source import SourceRecord
from research_agent.core.persistence.models.verified_source import (
    VerifiedSourceRecord,
)


class SQLAlchemyVerifiedSourceReader:
    """SQLAlchemy adapter for reading verified source domains."""

    def __init__(self, session_factory: sessionmaker):
        self.session_factory = session_factory

    def list_verified_domains(self) -> set[str]:
        statement = (
            select(SourceRecord.domain)
            .join(
                VerifiedSourceRecord,
                VerifiedSourceRecord.source_id == SourceRecord.id,
            )
        )

        with self.session_factory() as session:
            return set(session.scalars(statement).all())
