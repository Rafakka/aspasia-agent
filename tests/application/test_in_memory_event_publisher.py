


from research_agent.application.events import ResearchEvent
from research_agent.infraestructure.events.in_memory_event_publisher import (
    InMemoryEventPublisher,
)


def test_publish_and_retrieve_events():
    publisher = InMemoryEventPublisher()

    event: ResearchEvent = {
        "event_id": "evt-001",
        "research_id": "research-001",
        "type": "research_started",
        "payload": {"topic": "Brazilian politics"},
    }

    publisher.publish(event)

    events = publisher.get_events("research-001")

    assert events == [event]


def test_events_are_isolated_by_research():
    publisher = InMemoryEventPublisher()

    event_a: ResearchEvent = {
        "event_id": "evt-001",
        "research_id": "research-001",
        "type": "research_started",
        "payload": {},
    }

    event_b: ResearchEvent = {
        "event_id": "evt-002",
        "research_id": "research-002",
        "type": "research_started",
        "payload": {},
    }

    publisher.publish(event_a)
    publisher.publish(event_b)

    assert publisher.get_events("research-001") == [event_a]
    assert publisher.get_events("research-002") == [event_b]


def test_get_events_returns_a_copy():
    publisher = InMemoryEventPublisher()

    event: ResearchEvent = {
        "event_id": "evt-001",
        "research_id": "research-001",
        "type": "research_started",
        "payload": {},
    }

    publisher.publish(event)

    events = publisher.get_events("research-001")
    events.clear()

    assert publisher.get_events("research-001") == [event]

