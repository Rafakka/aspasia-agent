
from research_agent import nodes
from research_agent.state import SearchResult

from research_agent.ingestion.acquisition import (
    AcquisitionResult,
    AcquisitionStatus,
)
from research_agent.state import AcquiredResource

from types import SimpleNamespace

from research_agent.application.ports.language_model import GenerationResult

def test_synthesize_without_resources():
    class FakeLLM:
        def generate(self, prompt):
            raise AssertionError("LLM should not be called")

    runtime = SimpleNamespace(
        context=SimpleNamespace(language_model=FakeLLM())
    )

    result = nodes.synthesize(
        {"acquired_resources": []},
        runtime,
    )

    assert result["report"] == (
        "zero recursos, favor consultar busca de fontes"
    )

def test_synthesize_uses_acquired_resources():
    class FakeLLM:
        def generate(self, prompt):
            assert "Useful extracted content" in prompt
            assert "https://source.com" in prompt
            assert "Source A" in prompt

            return GenerationResult(
                text="# Research Report",
                usage=None,
            )

    runtime = SimpleNamespace(
        context=SimpleNamespace(language_model=FakeLLM())
    )

    resource = AcquiredResource(
        discoveries=[
            SearchResult(
                title="Source A",
                url="https://source.com",
            )
        ],
        acquisition=AcquisitionResult(
            status=AcquisitionStatus.SUCCESS,
            extracted_content="Useful extracted content",
        ),
    )

    result = nodes.synthesize(
        {
            "topic": "Research topic",
            "plan": {
                "objective": "Understand the topic",
                "outline": ["Background"],
            },
            "acquired_resources": [resource],
        },
        runtime,
    )

    assert result["report"] == "# Research Report"
