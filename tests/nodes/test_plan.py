
from research_agent import nodes

from types import SimpleNamespace

from research_agent.state import ResearchPlan, SearchResult, SourceSelection

class StubLLM:
    def __init__(self, response):
        self.response = response

    def generate_structured(self, prompt, schema):
        return self.response

    def generate(self, prompt):
        raise NotImplementedError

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

    runtime = SimpleNamespace(
        context=SimpleNamespace(
            language_model=stub,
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

    runtime = SimpleNamespace(
        context=SimpleNamespace(
            language_model=stub,
        )
    )

    out = nodes.plan(
        {"topic": "X", "feedback": "too narrow"},
        runtime,
    )

    assert out["plan"] == expected_plan.model_dump()
    assert out["feedback"] == ""
