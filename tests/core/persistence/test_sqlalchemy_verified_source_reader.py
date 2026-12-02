
from unittest.mock import MagicMock

from research_agent.core.persistence.repositories.sqlalchemy_verified_source_reader import (
    SQLAlchemyVerifiedSourceReader,
)


def test_list_verified_domains_opens_and_closes_session():
    session = MagicMock()
    session.scalars.return_value.all.return_value = [
        "bbc.com",
        "nytimes.com",
    ]

    session_context = MagicMock()
    session_context.__enter__.return_value = session

    session_factory = MagicMock(return_value=session_context)

    reader = SQLAlchemyVerifiedSourceReader(session_factory)

    result = reader.list_verified_domains()

    assert result == {"bbc.com", "nytimes.com"}
    session_factory.assert_called_once_with()
    session_context.__enter__.assert_called_once_with()
    session_context.__exit__.assert_called_once()


def test_list_verified_domains_returns_empty_set():
    session = MagicMock()
    session.scalars.return_value.all.return_value = []

    session_context = MagicMock()
    session_context.__enter__.return_value = session

    session_factory = MagicMock(return_value=session_context)

    reader = SQLAlchemyVerifiedSourceReader(session_factory)

    result = reader.list_verified_domains()

    assert result == set()
    session_context.__exit__.assert_called_once()

