
import pytest

from research_agent import nodes

from types import SimpleNamespace

from unittest.mock import MagicMock

from research_agent.state import ResearchPlan, SearchResult, SourceSelection

class StubLLM:
    def __init__(self, response):
        self.response = response

    def generate_structured(self, prompt, schema):
        return self.response

    def generate(self, prompt):
        raise NotImplementedError

class FailingLLM:
    def generate_structured(self, prompt: str, schema: type):
        raise RuntimeError("LLM unavailable")

PLAN = ResearchPlan(
    objective="Explain X",
    search_queries=["x basics", "x criticism"],
    outline=["Background", "Findings"],
).model_dump()


def test_select_sources_drops_hallucinated_urls():
    candidates = [
        SearchResult(title="A", url="https://a.com"),
        SearchResult(title="B", url="https://b.com"),
    ]

    selection = SourceSelection(
        urls=["https://a.com", "https://fake.invalid"],
        reasoning="test",
    )

    stub = StubLLM(selection)

    event_publisher = MagicMock()

    runtime = SimpleNamespace(
        context=SimpleNamespace(
            research_id="test-research-123",
            language_model=stub,
            event_publisher=event_publisher,
        )
    )

    out = nodes.select_sources(
        {
            "plan": PLAN,
            "search_results": candidates,
        },
        runtime,
    )

    assert [r.url for r in out["search_results"]] == ["https://a.com"]

def test_plan_node_returns_plan_and_clears_feedback(monkeypatch):
    expected_plan = ResearchPlan.model_validate(PLAN)

    stub = StubLLM(expected_plan)

    event_publisher = MagicMock()

    runtime = SimpleNamespace(
        context=SimpleNamespace(
            research_id="test-research-123",
            language_model=stub,
            event_publisher=event_publisher,
        )
    )

    out = nodes.plan(
        {"topic": "X", "feedback": "too narrow"},
        runtime,
    )

    assert out["plan"] == expected_plan.model_dump()
    assert out["feedback"] == ""

    published_events = [
        call.args[0]
        for call in event_publisher.publish.call_args_list
    ]

    assert len(published_events) == 2

    assert published_events[0]["type"] == "stage_started"
    assert published_events[0]["research_id"] == "test-research-123"
    assert published_events[0]["payload"]["stage"] == "planning"

    assert published_events[1]["type"] == "stage_completed"
    assert published_events[1]["research_id"] == "test-research-123"
    assert published_events[1]["payload"]["stage"] == "planning"
    assert published_events[1]["payload"]["status"] == "success"

def test_plan_node_publishes_error_when_llm_fails():
    event_publisher = MagicMock()

    runtime = SimpleNamespace(
        context=SimpleNamespace(
            research_id="test-research-123",
            language_model=FailingLLM(),
            event_publisher=event_publisher,
        )
    )

    with pytest.raises(RuntimeError, match="LLM unavailable"):
        nodes.plan(
            {"topic": "X"},
            runtime,
        )

    published_events = [
        call.args[0]
        for call in event_publisher.publish.call_args_list
    ]

    assert len(published_events) == 2
    assert published_events[0]["type"] == "stage_started"
    assert published_events[1]["type"] == "stage_completed"
    assert published_events[1]["payload"]["status"] == "error"
