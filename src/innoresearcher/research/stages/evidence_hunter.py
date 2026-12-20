"""Bounded ReAct multi-hop Gap Hunter sub-investigators for stubborn evidence gaps."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from loguru import logger
from pydantic_ai import RunContext, Tool, UsageLimits

from innoresearcher.core.logging import summarize_error
from innoresearcher.core.sources.citation_index import source_id_from_reference
from innoresearcher.plugins.retrieval.fetcher import focus_extract_text
from innoresearcher.plugins.retrieval.toolkit import ResearchToolkit
from innoresearcher.research.context_budget import format_explicit_constraints
from innoresearcher.research.prompts import load_prompt
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import GapHunterTarget, ResearchPlan


@dataclass(slots=True)
class GapHunterState:
    """Per-hunter scoped state sharing the run's global ``ResearchToolkit``."""

    toolkit: ResearchToolkit
    focus_topic: str
    fetch_max_chars: int
    discovered_ids: list[str] = field(default_factory=list)
    fetched_ids: list[str] = field(default_factory=list)
    max_steps: int = 6
    tool_calls: int = 0


def _record_tool_call(state: GapHunterState) -> str:
    state.tool_calls += 1
    if state.tool_calls >= state.max_steps - 2:
        return "\n[BUDGET NOTE] Wrap up briefly now with no further tool calls."
    return ""


async def _tool_search_sources(
    ctx: RunContext[GapHunterState],
    query: str,
    adapters: list[str] | None = None,
) -> str:
    """Search for primary evidence across 1-2 selected adapter IDs (default: ['web'])."""
    budget_note = _record_tool_call(ctx.deps)
    sources = await ctx.deps.toolkit.search(query, adapters=adapters, limit=6)
    if not sources:
        return f"No sources found for this query. Try broadening or rephrasing.{budget_note}"
    lines: list[str] = []
    for src in sources[:6]:
        if src.source_id not in ctx.deps.discovered_ids:
            ctx.deps.discovered_ids.append(src.source_id)
        snip = " ".join((src.snippet or "").split())[:220]
        oa = " [open-access-pdf]" if src.alt_fetch_urls else ""
        lines.append(f"- [S:{src.source_id}] ({src.adapter_id}{oa}) {src.title[:85]} :: {snip}")
    return "\n".join(lines) + budget_note


async def _tool_fetch_source(
    ctx: RunContext[GapHunterState],
    source_id: str,
) -> str:
    """Fetch full text of one promising source into the shared registry."""
    budget_note = _record_tool_call(ctx.deps)
    sid = source_id_from_reference(source_id)
    doc = await ctx.deps.toolkit.fetch(
        sid,
        focus_query=ctx.deps.focus_topic,
        max_chars=ctx.deps.fetch_max_chars,
    )
    if doc.status in {"ok", "cached"} and doc.text.strip():
        if sid not in ctx.deps.fetched_ids:
            ctx.deps.fetched_ids.append(sid)
        preview = focus_extract_text(doc.text, ctx.deps.focus_topic, 1800)
        return f"Fetched full text for [S:{sid}] ({doc.char_count} chars):\n{preview}{budget_note}"
    return (
        f"Full-text fetch unavailable for [S:{sid}] ({doc.error or doc.status}). "
        f"Use snippet or another source.{budget_note}"
    )


def _tool_read_source_excerpt(
    ctx: RunContext[GapHunterState],
    source_id: str,
    query: str = "",
) -> str:
    """Read a focused excerpt from a source's stored full text or snippet."""
    budget_note = _record_tool_call(ctx.deps)
    sid = source_id_from_reference(source_id)
    text, kind = ctx.deps.toolkit.read_source_text(sid)
    if not text:
        return f"No text available for [S:{sid}].{budget_note}"
    focused = focus_extract_text(text, query or ctx.deps.focus_topic, 2200)
    return f"[S:{sid}] ({kind}):\n{focused}{budget_note}"


GAP_HUNTER_TOOLS = [
    Tool(_tool_search_sources, name="search_sources", takes_ctx=True),
    Tool(_tool_fetch_source, name="fetch_source", takes_ctx=True),
    Tool(_tool_read_source_excerpt, name="read_source_excerpt", takes_ctx=True),
]


async def _run_one_hunter(
    target: GapHunterTarget,
    plan: ResearchPlan,
    runtime: ResearchRuntime,
) -> dict[str, object]:
    ev_cfg = runtime.config.evidence
    state = GapHunterState(
        toolkit=runtime.toolkit,
        focus_topic=f"{plan.topic_summary} {target.question}",
        fetch_max_chars=ev_cfg.fetch_max_chars,
        max_steps=ev_cfg.react_max_steps,
    )
    preferred = ", ".join(target.preferred_adapters) or "web"
    constraints = format_explicit_constraints(plan)
    constraint_block = f"[SCOPE & SOURCE CONSTRAINTS]\n{constraints}\n" if constraints else ""
    user_prompt = (
        f"[RESEARCH TOPIC]: {plan.topic_summary}\n"
        f"{constraint_block}"
        f"[STUBBORN GAP TARGET]: {target.target_key}\n"
        f"[SPECIFIC QUESTION TO RESOLVE]: {target.question}\n"
        f"[PREFERRED ADAPTERS]: {preferred}\n"
        f"[AVAILABLE RETRIEVAL ADAPTERS]\n{runtime.toolkit.format_adapter_catalog()}\n"
        f"[STEP BUDGET]: At most {ev_cfg.react_max_steps} model steps. Stop once verified evidence is found.\n"
    )
    summary = ""
    status = "ok"
    try:
        call = await runtime.router.run_text(
            "worker",
            stage="gap_hunter",
            system_prompt=load_prompt("gap_hunter"),
            user_prompt=user_prompt,
            tools=GAP_HUNTER_TOOLS,
            deps=state,
            retries=1,
            max_tokens_override=1024,
            usage_limits=UsageLimits(request_limit=ev_cfg.react_max_steps),
        )
        summary = call.output.strip()[:600]
    except Exception as exc:  # noqa: BLE001
        status = f"degraded:{type(exc).__name__}"
        logger.opt(exception=exc).warning(
            "[gap_hunter] degraded target={} discovered={} fetched={} err={}",
            target.target_key,
            len(state.discovered_ids),
            len(state.fetched_ids),
            summarize_error(exc),
        )

    return {
        "target_key": target.target_key,
        "status": status,
        "discovered": len(state.discovered_ids),
        "fetched": len(state.fetched_ids),
        "summary": summary,
    }


async def run_gap_hunters(
    targets: list[GapHunterTarget],
    plan: ResearchPlan,
    runtime: ResearchRuntime,
) -> list[dict[str, object]]:
    """Concurrently run up to ``evidence.react_gap_hunters`` bounded ReAct sub-investigators."""
    cap = runtime.config.evidence.react_gap_hunters
    selected = targets[:cap]
    if not selected:
        return []
    results = await asyncio.gather(*(_run_one_hunter(t, plan, runtime) for t in selected))
    runtime.events.emit(
        "gap_hunters_completed",
        stage="evidence",
        payload={
            "hunters": len(results),
            "discovered_total": sum(int(r["discovered"]) for r in results),
            "fetched_total": sum(int(r["fetched"]) for r in results),
        },
    )
    return list(results)


__all__ = ["GAP_HUNTER_TOOLS", "GapHunterState", "run_gap_hunters"]
