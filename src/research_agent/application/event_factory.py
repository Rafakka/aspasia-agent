

from research_agent.application.events import ResearchEvent, ResearchEventType
from research_agent.toolkit.ider import generate_id


def create_research_event(
    research_id: str,
    event_type: ResearchEventType,
    payload: dict,
) -> ResearchEvent:
    return {
        "event_id": generate_id(),
        "research_id": research_id,
        "type": event_type,
        "payload": payload,
    }
