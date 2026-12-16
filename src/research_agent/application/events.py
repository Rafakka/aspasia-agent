
from typing import Literal, TypedDict


ResearchEventType = Literal[
    "research_started",
    "stage_started",
    "stage_completed",
    "sources_selected",
    "sources_not_found",
    "source_discovered",
    "resource_acquired",
    "resource_extracted",
    "human_input_required",
    "report_ready",
    "research_failed",
]


class ResearchEvent(TypedDict):
    event_id: str
    research_id: str
    type: ResearchEventType
    payload: dict


class HumanInputRequired(TypedDict):
    request_id: str
    action: Literal[
        "source_configuration",
        "plan_approval",
    ]
    payload: dict


class HumanResponse(TypedDict):
    request_id: str
    decision: bool | dict

