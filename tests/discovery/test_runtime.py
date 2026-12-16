from research_agent.discovery.runtime import ResearchContext

from unittest.mock import MagicMock

class FakeVerifiedSourceReader:
    def list_verified_domains(self) -> set[str]:
        return {"bbc.com"}


def test_research_context_provides_verified_source_reader():
    reader = FakeVerifiedSourceReader()

    context = ResearchContext(
        research_id=MagicMock(),
        verified_source_reader=reader,
        resource_storage=MagicMock(),
        language_model=MagicMock(),
        event_publisher=MagicMock(),
    )

    assert context.verified_source_reader is reader
    assert context.verified_source_reader.list_verified_domains() == {
        "bbc.com"
    }
