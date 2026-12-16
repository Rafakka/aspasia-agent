

from types import SimpleNamespace

from unittest.mock import MagicMock

import pytest

from research_agent import nodes
from research_agent.discovery.runtime import ResearchContext
from research_agent.discovery.source_selection import SourceSelectionMode


class FakeVerifiedSourceReader:
    def __init__(self, domains: set[str]):
        self.domains = domains

    def list_verified_domains(self) -> set[str]:
        return self.domains


@pytest.fixture
def runtime():
    reader = FakeVerifiedSourceReader({"bbc.com"})

    return SimpleNamespace(
        context=ResearchContext(
            research_id=MagicMock(),
            verified_source_reader=reader,
            resource_storage=MagicMock(),
            language_model=MagicMock(),
            event_publisher=MagicMock(),
        )
    )


def test_configure_sources_uses_verified_catalog(
    runtime,
    session,
    registry_with_verified_sources,
    monkeypatch,
):
    session.commit()

    monkeypatch.setattr(
        nodes,
        "interrupt",
        lambda payload: True,
    )

    result = nodes.configure_sources({}, runtime)

    selection = result["source_selection"]

    assert selection.mode == SourceSelectionMode.VERIFIED_ONLY
    assert selection.verified_domains == {"bbc.com"}


def test_configure_sources_uses_all_when_user_declines(
    runtime,
    session,
    registry_with_verified_sources,
    monkeypatch,
):
    session.commit()

    monkeypatch.setattr(
        nodes,
        "interrupt",
        lambda payload: False,
    )

    result = nodes.configure_sources({}, runtime)

    selection = result["source_selection"]

    assert selection.mode == SourceSelectionMode.ALL


def test_configure_sources_falls_back_to_all_when_catalog_is_empty(
    monkeypatch,
    caplog,
):
    runtime = SimpleNamespace(
        context=ResearchContext(
            research_id=MagicMock(),
            verified_source_reader=FakeVerifiedSourceReader(set()),
            resource_storage=MagicMock(),
            language_model=MagicMock(),
            event_publisher=MagicMock(),
        )
    )

    monkeypatch.setattr(
        nodes,
        "interrupt",
        lambda payload: True,
    )

    result = nodes.configure_sources({}, runtime)

    selection = result["source_selection"]

    assert selection.mode == SourceSelectionMode.ALL
    assert "list" in caplog.text.lower()

