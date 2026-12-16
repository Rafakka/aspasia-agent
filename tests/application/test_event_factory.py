
from uuid import UUID

from research_agent.application.event_factory import create_research_event


def test_create_research_event_returns_valid_event():
    research_id = "research-123"
    payload = {"stage": "discovery"}

    event = create_research_event(
        research_id=research_id,
        event_type="research_started",
        payload=payload,
    )

    assert event["research_id"] == research_id
    assert event["type"] == "research_started"
    assert event["payload"] == payload

    # Verifica se o event_id é um UUID válido.
    UUID(event["event_id"])


def test_create_research_event_generates_unique_ids():
    first_event = create_research_event(
        research_id="research-123",
        event_type="research_started",
        payload={},
    )
    second_event = create_research_event(
        research_id="research-123",
        event_type="stage_started",
        payload={},
    )

    assert first_event["event_id"] != second_event["event_id"]


def test_create_research_event_preserves_research_id():
    research_id = "research-456"

    event = create_research_event(
        research_id=research_id,
        event_type="report_ready",
        payload={"report_id": "report-1"},
    )

    assert event["research_id"] == research_id
