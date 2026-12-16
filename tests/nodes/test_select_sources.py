
from types import SimpleNamespace
from unittest.mock import MagicMock

from research_agent import nodes
from research_agent.state import SourceSelection
from research_agent.state import SearchResult

PLAN = {
    "objective": "Test research",
    "search_queries": ["query"],
    "outline": ["Introduction"],
}


class StubLLM:
    def __init__(self, response):
        self.response = response

    def generate_structured(self, prompt: str, schema: type):
        return self.response


def create_runtime(llm):
    return SimpleNamespace(
        context=SimpleNamespace(
            research_id="test-research-123",
            language_model=llm,
            event_publisher=MagicMock(),
        )
    )


def test_select_sources_publishes_selected_sources():
    candidates = [
        SearchResult(
            title="A",
            url="https://a.com",
            snippet="Description A",
        ),
        SearchResult(
            title="B",
            url="https://b.com",
            snippet="Description B",
        ),
    ]

    selection = SourceSelection(
        urls=["https://a.com", "https://b.com"],
        reasoning="Both sources are relevant.",
    )

    runtime = create_runtime(StubLLM(selection))

    nodes.select_sources(
        {"plan": PLAN, "search_results": candidates},
        runtime,
    )

    events = [
        call.args[0]
        for call in runtime.context.event_publisher.publish.call_args_list
    ]

    assert [event["type"] for event in events] == [
        "stage_started",
        "sources_selected",
        "stage_completed",
    ]

    selected_payload = events[1]["payload"]

    assert selected_payload["count"] == 2
    assert selected_payload["sources"] == [
        {
            "title": "A",
            "url": "https://a.com",
            "snippet": "Description A",
            "domain": "a.com",
        },
        {
            "title": "B",
            "url": "https://b.com",
            "snippet": "Description B",
            "domain": "b.com",
        },
    ]

    assert all(
        event["research_id"] == "test-research-123"
        for event in events
        )

def test_select_sources_publishes_sources_not_found():
    runtime = create_runtime(StubLLM(None))

    nodes.select_sources(
        {"plan": PLAN, "search_results": []},
        runtime,
    )

    events = [
        call.args[0]
        for call in runtime.context.event_publisher.publish.call_args_list
    ]

    assert [event["type"] for event in events] == [
        "stage_started",
        "sources_not_found",
        "stage_completed",
    ]

    assert events[1]["payload"]["reason"] == "no_candidates"
    assert events[2]["payload"]["status"] == "success"

def test_select_sources_does_not_publish_hallucinated_urls():
    candidates = [
        SearchResult(
            title="A",
            url="https://a.com",
            snippet="Description A",
        ),
        SearchResult(
            title="B",
            url="https://b.com",
            snippet="Description B",
        ),
    ]

    selection = SourceSelection(
        urls=["https://a.com", "https://fake.invalid"],
        reasoning="Test",
    )

    runtime = create_runtime(StubLLM(selection))

    nodes.select_sources(
        {"plan": PLAN, "search_results": candidates},
        runtime,
    )

    events = [
        call.args[0]
        for call in runtime.context.event_publisher.publish.call_args_list
    ]

    selected_event = next(
        event for event in events
        if event["type"] == "sources_selected"
    )

    assert selected_event["payload"]["count"] == 1
    assert [
        source["url"]
        for source in selected_event["payload"]["sources"]
    ] == ["https://a.com"]

import pytest


class FailingLLM:
    def generate_structured(self, prompt: str, schema: type):
        raise RuntimeError("LLM unavailable")


def test_select_sources_publishes_error_when_llm_fails():
    candidates = [
        SearchResult(
            title="A",
            url="https://a.com",
            snippet="Description A",
        ),
    ]

    runtime = create_runtime(FailingLLM())

    with pytest.raises(RuntimeError, match="LLM unavailable"):
        nodes.select_sources(
            {"plan": PLAN, "search_results": candidates},
            runtime,
        )

    events = [
        call.args[0]
        for call in runtime.context.event_publisher.publish.call_args_list
    ]

    assert [event["type"] for event in events] == [
        "stage_started",
        "stage_completed",
    ]

    assert events[1]["payload"]["status"] == "error"


