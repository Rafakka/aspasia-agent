


from typing import Protocol

from research_agent.application.events import ResearchEvent


class EventPublisher(Protocol):
    def publish(self, event: ResearchEvent) -> None:
        ...

