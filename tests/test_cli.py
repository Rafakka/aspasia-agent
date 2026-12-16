


import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from langgraph.types import Command

from research_agent import cli


class RecordingPublisher:
    def __init__(self):
        self.events = []

    def publish(self, event):
        self.events.append(event)


@pytest.fixture
def cli_setup(monkeypatch, tmp_path):
    publisher = RecordingPublisher()

    monkeypatch.setattr(cli, "setup_tracing", lambda: "trace.json")
    monkeypatch.setattr(cli, "compile_graph", lambda: MagicMock())
    monkeypatch.setattr(cli, "SessionLocal", MagicMock())

    monkeypatch.setattr(
        cli,
        "SQLAlchemyVerifiedSourceReader",
        lambda session_factory: MagicMock(),
    )
    monkeypatch.setattr(
        cli,
        "LocalResourceStorage",
        lambda: MagicMock(),
    )
    monkeypatch.setattr(
        cli,
        "OllamaLanguageModel",
        lambda: MagicMock(),
    )
    monkeypatch.setattr(
        cli,
        "InMemoryEventPublisher",
        lambda: publisher,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "research-agent",
            "Test research topic",
            "--out-dir",
            str(tmp_path),
        ],
    )

    return SimpleNamespace(
        publisher=publisher,
        output_dir=tmp_path,
    )


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def test_slugify():
    assert cli._slugify("Artificial Intelligence") == (
        "artificial-intelligence"
    )


def test_slugify_with_special_characters():
    assert cli._slugify("C++ & Python: A Comparison!") == (
        "c-python-a-comparison"
    )


def test_slugify_empty_string():
    assert cli._slugify("") == "report"


def test_resolve_interrupt_source_configuration(monkeypatch):
    ask = MagicMock(return_value=True)

    monkeypatch.setattr(
        cli,
        "_ask_source_configuration",
        ask,
    )

    result = cli._resolve_interrupt(
        {
            "type": "source_configuration",
            "verified_source_count": 5,
        },
        auto=False,
    )

    assert result is True
    ask.assert_called_once_with(
        verified_source_count=5,
        auto=False,
    )


def test_resolve_interrupt_plan_approval(monkeypatch):
    expected = {"action": "approve"}
    ask = MagicMock(return_value=expected)

    monkeypatch.setattr(
        cli,
        "_ask_approval",
        ask,
    )

    plan = {"objective": "Understand the topic"}

    result = cli._resolve_interrupt(
        {
            "type": "plan_approval",
            "plan": plan,
        },
        auto=True,
    )

    assert result == expected
    ask.assert_called_once_with(
        plan=plan,
        auto=True,
    )


def test_resolve_interrupt_unknown_type():
    with pytest.raises(ValueError, match="Unknown interrupt payload"):
        cli._resolve_interrupt(
            {"type": "unknown"},
            auto=False,
        )


# ---------------------------------------------------------
# Successful execution
# ---------------------------------------------------------

def test_main_publishes_research_started_and_completed(
    monkeypatch,
    cli_setup,
):
    monkeypatch.setattr(
        cli,
        "_stream_graph",
        lambda *args: {
            "report": "# Research Report",
            "sources": [],
        },
    )

    cli.main()

    events = cli_setup.publisher.events
    event_types = [event["type"] for event in events]

    assert event_types == [
        "research_started",
        "research_completed",
    ]

    assert events[0]["payload"]["topic"] == "Test research topic"

    assert events[0]["research_id"] == events[1]["research_id"]

    assert events[1]["payload"] == {
        "status": "success",
        "report_available": True,
    }

    report_path = (
        cli_setup.output_dir / "report-test-research-topic.md"
    )

    assert report_path.exists()
    assert report_path.read_text(encoding="utf-8") == (
        "# Research Report"
    )


# ---------------------------------------------------------
# Human interruption and graph resume
# ---------------------------------------------------------

def test_main_resumes_graph_after_human_interruption(
    monkeypatch,
    cli_setup,
):
    interrupt_payload = {
        "type": "plan_approval",
        "plan": {"objective": "Understand the topic"},
    }

    first_result = {
        "__interrupt__": [
            SimpleNamespace(value=interrupt_payload)
        ]
    }

    second_result = {
        "report": "# Resumed Research Report",
        "sources": [],
    }

    stream_graph = MagicMock(
        side_effect=[first_result, second_result]
    )

    resolve_interrupt = MagicMock(
        return_value={"action": "approve"}
    )

    monkeypatch.setattr(cli, "_stream_graph", stream_graph)
    monkeypatch.setattr(
        cli,
        "_resolve_interrupt",
        resolve_interrupt,
    )

    cli.main()

    assert stream_graph.call_count == 2

    resolve_interrupt.assert_called_once_with(
        interrupt_payload,
        False,
    )

    second_call_input = stream_graph.call_args_list[1].args[1]

    assert isinstance(second_call_input, Command)

    event_types = [
        event["type"]
        for event in cli_setup.publisher.events
    ]

    assert event_types == [
        "research_started",
        "research_completed",
    ]

    report_path = (
        cli_setup.output_dir / "report-test-research-topic.md"
    )

    assert report_path.read_text(encoding="utf-8") == (
        "# Resumed Research Report"
    )


# ---------------------------------------------------------
# Execution failures
# ---------------------------------------------------------

def test_main_publishes_research_failed_on_execution_error(
    monkeypatch,
    cli_setup,
):
    def fail_execution(*args):
        raise ConnectionError("Connection refused")

    monkeypatch.setattr(
        cli,
        "_stream_graph",
        fail_execution,
    )

    with pytest.raises(ConnectionError, match="Connection refused"):
        cli.main()

    events = cli_setup.publisher.events
    event_types = [event["type"] for event in events]

    assert event_types == [
        "research_started",
        "research_failed",
    ]

    failed_event = events[-1]

    assert failed_event["payload"] == {
        "reason": "execution_error",
        "error_type": "ConnectionError",
        "message": "Connection refused",
    }

    assert events[0]["research_id"] == failed_event["research_id"]


def test_main_does_not_publish_completed_after_execution_error(
    monkeypatch,
    cli_setup,
):
    monkeypatch.setattr(
        cli,
        "_stream_graph",
        MagicMock(side_effect=RuntimeError("Graph failure")),
    )

    with pytest.raises(RuntimeError, match="Graph failure"):
        cli.main()

    event_types = [
        event["type"]
        for event in cli_setup.publisher.events
    ]

    assert "research_completed" not in event_types


# ---------------------------------------------------------
# Missing report
# ---------------------------------------------------------

def test_main_publishes_research_failed_when_report_is_missing(
    monkeypatch,
    cli_setup,
):
    monkeypatch.setattr(
        cli,
        "_stream_graph",
        lambda *args: {"report": ""},
    )

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 1

    events = cli_setup.publisher.events
    event_types = [event["type"] for event in events]

    assert event_types == [
        "research_started",
        "research_failed",
    ]

    assert events[-1]["payload"] == {
        "reason": "report_not_generated",
    }


# ---------------------------------------------------------
# Publisher failure
# ---------------------------------------------------------

def test_main_preserves_original_exception_if_failure_event_publish_fails(
    monkeypatch,
    cli_setup,
):
    class FailingPublisher:
        def __init__(self):
            self.events = []

        def publish(self, event):
            self.events.append(event)

            if event["type"] == "research_failed":
                raise RuntimeError("Publisher unavailable")

    publisher = FailingPublisher()

    monkeypatch.setattr(
        cli,
        "InMemoryEventPublisher",
        lambda: publisher,
    )

    monkeypatch.setattr(
        cli,
        "_stream_graph",
        MagicMock(side_effect=ConnectionError("Original failure")),
    )

    with pytest.raises(
        ConnectionError,
        match="Original failure",
    ):
        cli.main()

    assert [event["type"] for event in publisher.events] == [
        "research_started",
        "research_failed",
    ]

