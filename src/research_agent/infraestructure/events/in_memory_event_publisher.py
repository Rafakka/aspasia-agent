
from collections import defaultdict
from threading import Lock

from research_agent.application.events import ResearchEvent
from research_agent.application.ports.event_publisher import EventPublisher


class InMemoryEventPublisher:
    def __init__(self) -> None:
        self._events: dict[str, list[ResearchEvent]] = defaultdict(list)
        self._lock = Lock()

    def publish(self, event: ResearchEvent) -> None:
        with self._lock:
            self._events[event["research_id"]].append(event)

    def get_events(self, research_id: str) -> list[ResearchEvent]:
        with self._lock:
            return list(self._events[research_id])

