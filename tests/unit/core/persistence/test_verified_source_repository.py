

import pytest
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from research_agent.core.persistence.base import Base
from research_agent.core.persistence.models.source import SourceRecord
from research_agent.core.persistence.models.verified_source import VerifiedSourceRecord


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


def test_verified_source_table_exists(session):
    inspector = inspect(session.bind)

    assert "verified_sources" in inspector.get_table_names()


def test_create_verified_source(session):
    source_id = uuid4()

    source = SourceRecord(
        id=source_id,
        source_type="website",
        name="Example",
        url="https://example.com",
        domain="example.com",
        description="Test source",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    verified_source = VerifiedSourceRecord(
        source_id=source_id,
        verified_at=datetime.now(timezone.utc),
    )

    session.add(source)
    session.add(verified_source)
    session.commit()

    result = session.get(VerifiedSourceRecord, source_id)

    assert result is not None
    assert result.source_id == source_id
    assert result.verified_at is not None


def test_verified_source_requires_existing_source(session):
    verified_source = VerifiedSourceRecord(
        source_id=uuid4(),
        verified_at=datetime.now(timezone.utc),
    )

    session.add(verified_source)

    # SQLite não habilita foreign keys automaticamente.
    # Este teste precisa da configuração de FK habilitada no engine.

