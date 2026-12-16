import pytest

from unittest.mock import MagicMock

from research_agent import nodes
from research_agent.state import SearchResult

from research_agent.ingestion.acquisition import (
    AcquisitionResult,
    AcquisitionStatus,
)
from research_agent.state import AcquiredResource

from types import SimpleNamespace

from research_agent.application.ports.language_model import GenerationResult

def make_runtime(language_model):
    return SimpleNamespace(
        context=SimpleNamespace(
            research_id="research-test",
            language_model=language_model,
            event_publisher=MagicMock(),
        )
    )

def test_synthesize_without_resources():
    class FakeLLM:
        def generate(self, prompt):
            raise AssertionError("LLM should not be called")

    runtime = make_runtime(FakeLLM())

    result = nodes.synthesize(
        {"acquired_resources": []},
        runtime,
    )

    assert result["report"] == (
        "zero recursos, favor consultar busca de fontes"
    )

    events = [
        call.args[0]
        for call in runtime.context.event_publisher.publish.call_args_list
    ]

    assert [event["type"] for event in events] == [
        "stage_started",
        "stage_completed",
    ]

    assert events[1]["payload"]["status"] == "skipped"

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

    runtime = make_runtime(FakeLLM())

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

    events = [
        call.args[0]
        for call in runtime.context.event_publisher.publish.call_args_list
    ]

    assert [event["type"] for event in events] == [
        "stage_started",
        "stage_completed",
        "report_ready",
    ]

    assert events[1]["payload"]["status"] == "success"

    assert events[2]["payload"] == {
        "format": "markdown",
        "status": "ready",
    }

def test_synthesize_publishes_error_when_llm_fails():
    class FakeLLM:
        def generate(self, prompt):
            raise RuntimeError("LLM unavailable")

    runtime = make_runtime(FakeLLM())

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

    with pytest.raises(RuntimeError, match="LLM unavailable"):
        nodes.synthesize(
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

    events = [
        call.args[0]
        for call in runtime.context.event_publisher.publish.call_args_list
    ]

    assert [event["type"] for event in events] == [
        "stage_started",
        "stage_completed",
    ]

    assert events[1]["payload"]["status"] == "error"
