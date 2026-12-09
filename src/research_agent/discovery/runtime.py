from dataclasses import dataclass

from research_agent.application.ports.resource_storage import (
    ResourceStorage,
)
from research_agent.application.ports.verified_source_reader import (
    VerifiedSourceReader,
)


@dataclass(frozen=True)
class ResearchContext:
    verified_source_reader: VerifiedSourceReader
    resource_storage: ResourceStorage
