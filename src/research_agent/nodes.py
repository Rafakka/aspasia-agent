"""Graph nodes. Each node is a plain function over ResearchState, so each can be tested alone."""

import logging

from urllib.parse import urlparse

from time import perf_counter

from langgraph.runtime import Runtime

from langgraph.config import get_stream_writer

from langgraph.types import Command, interrupt

from concurrent.futures import ThreadPoolExecutor

from research_agent.discovery.runtime import ResearchContext

from research_agent.discovery.source_filter import SourceFilter

from research_agent.core.observability.events import (
        operation_started,
        operation_finished,
        )

from research_agent.discovery.source_selection import (
        SourceSelectionConfig,
        SourceSelectionMode,
        )

from research_agent.discovery.fetcher import fetch_resources

from research_agent.application.event_factory import create_research_event

from research_agent.application.events import ResearchEventType

from . import config
from .toolkit import filters, search as search_tool

from .state import (
    AcquiredResource,
    ResearchPlan,
    ResearchState,
    SourceSelection,
)

log = logging.getLogger("research_agent.nodes")

PLAN_PROMPT = """You are a research planner. Produce a research plan for this topic:

<topic>
{topic}
</topic>

{feedback_block}

LANGUAGE REQUIREMENTS:
- Identify the language used in the user's original topic.
- Write the research objective in that language.
- Generate all search queries in that language.
- Write all report outline headings in that language.
- Preserve proper nouns and technical terminology.
- Do not translate the user's topic unless necessary.

RESEARCH PLANNING REQUIREMENTS:
- Design 3-5 web search queries.
- Cover complementary angles:
  definitions and background, historical context, current state,
  data or evidence, criticism and open questions.
- Avoid redundant queries.
- Prefer specific search terms over unnecessarily long questions.
- Consider terminology commonly used in the topic's original language.

Produce an objective, search queries, and an outline of 4-6 section headings."""

SELECT_PROMPT = """You are selecting sources for a research report.

Objective: {objective}

Candidate search results:
{candidates}

Pick the {max_sources} URLs most likely to contain substantive, citable information.
Prefer primary sources, documentation, and in-depth articles over thin listicles or
SEO pages. Avoid picking two URLs from the same site unless clearly warranted."""

SYNTHESIZE_PROMPT = """Write a research report in markdown on the topic below, using ONLY the
provided sources as evidence.

<topic>
{topic}
</topic>

Objective: {objective}

Follow this outline (adjust wording, keep the structure):
{outline}

<sources>
{sources}
</sources>

Requirements:
- Start with a `# <title>` heading and a 3-4 sentence executive summary.
- Cite claims inline with bracketed source numbers, e.g. [1] or [2][3].
- If sources disagree or evidence is thin, say so explicitly — do not paper over gaps.
- End with a `## Sources` section listing each source as `[n] Title — URL`.
- Do not invent facts that are not in the sources."""


def publish_event(
    runtime: Runtime[ResearchContext],
    event_type: ResearchEventType,
    payload: dict,
) -> None:
    runtime.context.event_publisher.publish(
        create_research_event(
            research_id=runtime.context.research_id,
            event_type=event_type,
            payload=payload,
        )
    )

def plan(
        state: ResearchState,
        runtime: Runtime[ResearchContext],
        ) -> dict:
    """Draft (or, with human feedback, redraft) the research plan."""

    feedback = state.get("feedback", "")
    feedback_block = (
        f"\nA human reviewer rejected the previous plan with this feedback — address it:\n"
        f"<feedback>\n{feedback}\n</feedback>\n"
        if feedback
        else ""
    )

    log.info("plan: drafting plan for topic %r%s", state["topic"], " (revision)" if feedback else "")

    prompt = PLAN_PROMPT.format(
            topic=state["topic"],
            feedback_block=feedback_block,
            )
    try:
        writer = get_stream_writer()
    except RuntimeError:
        writer = lambda event: None

    publish_event(
            runtime,
            "stage_started",
            {
                "stage":"planning",
                "description":"Drafting the research plan",
                },
            )

    writer(operation_started("planner"))

    started_at = perf_counter()
    status = "success"

    try:
        research_plan = runtime.context.language_model.generate_structured(
            prompt=prompt,
            schema=ResearchPlan,
        )
    except Exception:
        status = "error"
        raise
    finally:
        duration = perf_counter() - started_at

        writer(
                operation_finished(
                    operation="planner",
                    duration=duration,
                    status=status,
                    )
                )
        publish_event(
            runtime,
            "stage_completed",
            {
                "stage": "planning",
                "status": status,
                "duration": duration,
            },
        )

    log.info("plan: objective=%r queries=%s", research_plan.objective, research_plan.search_queries)
    # stored as a plain dict so checkpointed state stays serializer-friendly
    return {"plan": research_plan.model_dump(), "feedback": ""}


def approve_plan(state: ResearchState) -> Command:
    """Human-in-the-loop gate: pause the graph until a person approves the plan.

    interrupt() checkpoints the run and surfaces the payload to the caller;
    the graph resumes only when the caller sends Command(resume=<decision>).
    """
    decision = interrupt(
        {
            "type": "plan_approval",
            "plan": state["plan"],
        }
    )
    if isinstance(decision, dict) and decision.get("action") == "revise":
        log.info("approve_plan: human requested revision: %r", decision.get("feedback", ""))
        return Command(goto="plan", update={"feedback": decision.get("feedback", "")})
    log.info("approve_plan: plan approved by human")
    return Command(goto="configure_sources")


def configure_sources(
    state: ResearchState,
    runtime: Runtime[ResearchContext],
) -> dict:
    """Configure whether research should use the verified source catalog."""

    verified_domains = (
                        runtime.context.verified_source_reader.list_verified_domains()
                        )

    decision = interrupt(
        {
            "type": "source_configuration",
            "question": (
                "Do you want to restrict research to your "
                "pre-approved sources?"
            ),
            "verified_source_count": len(verified_domains),
        }
    )

    if decision is False:
        log.info("configure_sources: searching all sources")
        return {
            "source_selection": SourceSelectionConfig(
                mode=SourceSelectionMode.ALL
            )
        }

    if decision is not True:
        raise ValueError("Invalid source configuration decision.")

    if not verified_domains:
        log.warning(
            "configure_sources: verified source list is empty; "
            "searching all sources"
        )
        return {
            "source_selection": SourceSelectionConfig(
                mode=SourceSelectionMode.ALL
            )
        }

    log.info(
        "configure_sources: restricting search to %d verified domains",
        len(verified_domains),
    )

    return {
        "source_selection": SourceSelectionConfig(
            mode=SourceSelectionMode.VERIFIED_ONLY,
            verified_domains=verified_domains,
        )
    }


def search(state: ResearchState) -> dict:
    round_num = state.get("search_round", 0) + 1
    queries = list(state["plan"]["search_queries"])

    if round_num > 1:
        queries = [
            f"{state['topic']} overview",
            f"{state['topic']} analysis",
        ] + queries

        log.info(
            "search: broadening queries for round %d",
            round_num,
        )

    with ThreadPoolExecutor(max_workers=5) as executor:
        batches = list(
            executor.map(search_tool.web_search, queries)
        )

    results = [
        result
        for batch in batches
        for result in batch
    ]

    # 1. Remove resultados duplicados
    unique = filters.dedupe_results(results)

    # 2. Recupera a configuração de seleção de fontes
    # Se ela não existir, utiliza ALL como padrão.
    source_selection = state.get("source_selection")

    if source_selection is None:
        source_selection = SourceSelectionConfig(
            mode=SourceSelectionMode.ALL
        )

    # 3. Aplica a política de seleção de fontes
    filtered = SourceFilter.apply(
        results=unique,
        config=source_selection,
        get_url=lambda result: result.url,
    )

    log.info(
        "search: round %d collected %d unique results, "
        "%d remaining after source filtering",
        round_num,
        len(unique),
        len(filtered),
    )

    return {
        "search_results": filtered,
        "search_round": round_num,
    }

def select_sources(
    state: ResearchState,
    runtime: Runtime[ResearchContext],
) -> dict:
    """LLM triage: pick which search results are worth fetching."""

    candidates = state["search_results"]

    publish_event(
        runtime,
        "stage_started",
        {
            "stage": "source_selection",
            "description": "Selecting relevant sources",
        },
    )

    if not candidates:
        publish_event(
            runtime,
            "sources_not_found",
            {"reason": "no_candidates"},
        )

        publish_event(
            runtime,
            "stage_completed",
            {
                "stage": "source_selection",
                "status": "success",
            },
        )

        return {"search_results": []}

    listing = "\n".join(
        f"- {r.title}\n  {r.url}\n  {r.snippet}"
        for r in candidates[:40]
    )

    prompt = SELECT_PROMPT.format(
        objective=state["plan"]["objective"],
        candidates=listing,
        max_sources=config.MAX_SOURCES,
    )


    log.info(
        "select_sources: sending %d candidates, %d characters to LLM",
        min(len(candidates), 40),
        len(prompt),
    )



    try:
        writer = get_stream_writer()
    except RuntimeError:
        writer = lambda event: None

    writer(operation_started("select_sources"))

    started_at = perf_counter()
    status = "success"

    try:
        selection = runtime.context.language_model.generate_structured(
            prompt=prompt,
            schema=SourceSelection,
        )

        by_url = {r.url: r for r in candidates}

        chosen = [
            by_url[url]
            for url in selection.urls
            if url in by_url
        ][: config.MAX_SOURCES]

        if chosen:
            publish_event(
                runtime,
                "sources_selected",
                {
                    "count": len(chosen),
                    "sources": [
                        {
                            "title": source.title,
                            "url": source.url,
                            "snippet": source.snippet,
                            "domain": urlparse(source.url).netloc,
                        }
                        for source in chosen
                    ],
                },
            )
        else:
            publish_event(
                runtime,
                "sources_not_found",
                {"reason": "no_eligible_sources"},
            )

        log.info(
            "select_sources: LLM completed in %.2f seconds",
            perf_counter() - started_at,
        )

        return {"search_results": chosen}

    except Exception:
        status = "error"
        raise

    finally:
        elapsed = perf_counter() - started_at

        writer(
            operation_finished(
                operation="select_sources",
                duration=elapsed,
                status=status,
            )
        )

        publish_event(
            runtime,
            "stage_completed",
            {
                "stage": "source_selection",
                "status": status,
                "duration": elapsed,
            },
        )


def fetch(
    state: ResearchState,
    runtime: Runtime[ResearchContext],
) -> dict:
    """Acquire selected sources and publish individual progress events."""

    def on_acquisition_completed(
        resource_record: AcquiredResource,
    ) -> None:
        acquisition = resource_record.acquisition
        resource = acquisition.resource

        discovery = resource_record.discoveries[0]

        publish_event(
            runtime,
            "resource_acquired",
            {
                "resource_id": str(resource.id) if resource else None,
                "title": discovery.title,
                "original_url": acquisition.original_url,
                "final_url": acquisition.final_url,
                "resource_type": (
                    resource.resource_type.value if resource else None
                ),
                "status": acquisition.status.value,
                "attempt": resource_record.attempt_count,
            },
        )

        if (
            resource is not None
            and acquisition.extracted_content
            and acquisition.extracted_content.strip()
        ):
            publish_event(
                runtime,
                "resource_extracted",
                {
                    "resource_id": str(resource.id),
                    "title": discovery.title,
                    "content_available": True,
                },
            )

    publish_event(
        runtime,
        "stage_started",
        {
            "stage": "acquisition",
            "description": "Acquiring selected resources",
        },
    )

    start = perf_counter()
    status = "success"

    try:
        acquired_resources = fetch_resources(
            search_results=state.get("search_results", []),
            acquired_resources=state.get("acquired_resources", []),
            resource_storage=runtime.context.resource_storage,
            on_acquisition_completed=on_acquisition_completed,
        )
    except Exception:
        status = "error"
        raise
    finally:
        duration = perf_counter() - start

        publish_event(
            runtime,
            "stage_completed",
            {
                "stage": "acquisition",
                "status": status,
                "duration": duration,
            },
        )

    log.info(
        "[PERF] fetch_resources | duration=%.2fs | resources=%d",
        duration,
        len(acquired_resources),
    )

    return {"acquired_resources": acquired_resources}

def route_after_fetch(state: ResearchState) -> str:
    """Branch based on unique usable sources, or search again."""

    acquired_resources = state.get("acquired_resources", [])

    usable_results = [
        discovery
        for item in acquired_resources
        if (
            item.acquisition.extracted_content
            and item.acquisition.extracted_content.strip()
        )
        for discovery in item.discoveries
    ]

    unique_results = filters.dedupe_results(usable_results)

    grouped_sources = filters.group_results_by_source_domain(
        unique_results
    )

    have = len(grouped_sources)

    if (
        have >= config.MIN_SOURCES
        or state.get("search_round", 0) >= config.MAX_SEARCH_ROUNDS
    ):
        log.info("route: %d unique usable sources -> synthesize", have)
        return "synthesize"

    log.info(
        "route: only %d unique usable sources (< %d) -> another search round",
        have,
        config.MIN_SOURCES,
    )

    return "search"



def synthesize(
    state: ResearchState,
    runtime: Runtime[ResearchContext],
) -> dict:
    """Write the final cited markdown report from acquired resources."""

    publish_event(
        runtime,
        "stage_started",
        {
            "stage": "synthesis",
            "description": "Generating the research report",
        },
    )

    started_at = perf_counter()
    status = "success"

    try:
        usable_resources = [
            item
            for item in state.get("acquired_resources", [])
            if (
                item.acquisition.extracted_content
                and item.acquisition.extracted_content.strip()
            )
        ]

        if not usable_resources:
            status = "skipped"
            log.warning("synthesize: no usable resources available")
            return {
                "report": "zero recursos, favor consultar busca de fontes"
            }

        source_blocks = "\n\n".join(
            (
                f'<source id="{i}">\n'
                f'<discoveries>\n'
                + "\n".join(
                    f'<discovery title="{discovery.title}" '
                    f'url="{discovery.url}" />'
                    for discovery in item.discoveries
                )
                + '\n</discoveries>\n'
                f'{item.acquisition.extracted_content}\n'
                f'</source>'
            )
            for i, item in enumerate(usable_resources, start=1)
        )

        outline = "\n".join(
            f"- {heading}" for heading in state["plan"]["outline"]
        )

        log.info(
            "synthesize: writing report from %d usable resources",
            len(usable_resources),
        )

        prompt = SYNTHESIZE_PROMPT.format(
            topic=state["topic"],
            objective=state["plan"]["objective"],
            outline=outline,
            sources=source_blocks,
        )

        with open("debug_synthesis_prompt.txt", "w", encoding="utf-8") as file:
            file.write(prompt)

        response = runtime.context.language_model.generate(prompt)

        usage = response.usage

        if usage:
            log.info(
                "synthesize: done (input_tokens=%s output_tokens=%s)",
                usage.input_tokens,
                usage.output_tokens,
            )

    except Exception:
        status = "error"
        raise

    finally:
        duration = perf_counter() - started_at

        publish_event(
            runtime,
            "stage_completed",
            {
                "stage": "synthesis",
                "status": status,
                "duration": duration,
            },
        )

    publish_event(
        runtime,
        "report_ready",
        {
            "format": "markdown",
            "status": "ready",
        },
    )

    return {"report": response.text}

