"""Stage 1: Scout-First orientation probe + multi-perspective plan and DeliverableRubric."""

from __future__ import annotations

import asyncio
import re
import time

from loguru import logger

from innoresearcher.core.logging import sanitize_log_text, summarize_error
from innoresearcher.core.models import StageReceipt
from innoresearcher.plugins.retrieval.toolkit import RetrievedSource
from innoresearcher.research.prompts import load_prompt
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import ResearchPlan, RunRequest, ScoutQueryBatch

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_WAVE1_COUNT = {"quick": 6, "standard": 12, "deep": 16}


def detect_default_language(query: str) -> str:
    cjk_count = len(_CJK_RE.findall(query or ""))
    return "zh" if cjk_count >= 4 else "en"


def _format_scout_observations(sources: list[RetrievedSource], *, limit: int = 16) -> str:
    if not sources:
        return "(Scout probe disabled or returned no snippets.)"
    ranked = sorted(sources, key=lambda s: s.score, reverse=True)
    lines: list[str] = []
    seen_families: set[str] = set()
    for src in ranked:
        fam = src.source_family_id or src.source_id
        if fam in seen_families:
            continue
        seen_families.add(fam)
        snippet = " ".join((src.snippet or "").split())[:260]
        lines.append(
            f"- [S:{src.source_id}] ({src.adapter_id}) {src.title[:90]}"
            + (f" ({src.published})" if src.published else "")
            + (f"\n  Snippet: {snippet}" if snippet else "")
        )
        if len(lines) >= limit:
            break
    return "\n".join(lines)


async def _run_scout_probe(
    request: RunRequest,
    runtime: ResearchRuntime,
) -> tuple[list[str], list[RetrievedSource]]:
    """Run 3-4 fast search-only scout queries (~2-3s) so Stage 1b never plans blind."""
    ev_cfg = runtime.config.evidence
    if not ev_cfg.scout_enabled:
        return [], []
    lang_hint = request.language or detect_default_language(request.query)
    scout_prompt = (
        f"[USER RESEARCH REQUEST]\n{request.query.strip()}\n\n"
        f"- Suggested language: {lang_hint}\n"
        f"- Generate {ev_cfg.scout_query_limit} fast orientation queries.\n\n"
        f"[AVAILABLE RETRIEVAL ADAPTERS]\n{runtime.toolkit.format_adapter_catalog()}\n"
    )
    try:
        call = await runtime.router.run_structured(
            "worker",
            stage="scout",
            system_prompt=load_prompt("scout"),
            user_prompt=scout_prompt,
            output_type=ScoutQueryBatch,
            retries=1,
            max_tokens_override=512,
        )
        queries = call.output.queries[: ev_cfg.scout_query_limit]
    except Exception as exc:  # noqa: BLE001
        logger.opt(exception=exc).warning("[plan] scout probe failed, continuing without scout: {}", summarize_error(exc))
        return [], []

    nested = await asyncio.gather(
        *(runtime.toolkit.search(q.query, adapters=q.adapters, limit=6) for q in queries),
        return_exceptions=True,
    )
    merged: dict[str, RetrievedSource] = {}
    for planned, group in zip(queries, nested, strict=True):
        if isinstance(group, list):
            for src in group:
                merged[src.source_id] = src
        elif isinstance(group, Exception):
            logger.opt(exception=group).warning(
                "[plan] scout search failed query={!r} err={}",
                sanitize_log_text(planned.query, max_chars=80),
                summarize_error(group),
            )

    executed = [q.query for q in queries]
    sources = list(merged.values())
    runtime.store.write_json(
        "artifacts/scout_results.json",
        {
            "queries": [q.model_dump(mode="json") for q in queries],
            "sources_found": len(sources),
            "top_titles": [s.title[:100] for s in sources[:16]],
        },
    )
    runtime.events.emit(
        "scout_completed",
        stage="plan",
        payload={"queries": len(executed), "sources_found": len(sources)},
    )
    return executed, sources


def _build_plan_user_prompt(
    request: RunRequest,
    target_queries: int,
    scout_sources: list[RetrievedSource],
    adapter_catalog: str,
) -> str:
    lang_hint = request.language or detect_default_language(request.query)
    return (
        f"[USER RESEARCH REQUEST]\n{request.query.strip()}\n\n"
        f"[PLANNING PARAMETERS]\n"
        f"- Depth preset: {request.depth}\n"
        f"- Target Wave-1 query count: {target_queries}\n"
        f"- Suggested default language (override only if request explicitly specifies otherwise): {lang_hint}\n\n"
        f"[AVAILABLE RETRIEVAL ADAPTERS (pick 1-2 per query)]\n{adapter_catalog}\n\n"
        f"[SCOUT OBSERVATIONS]\n{_format_scout_observations(scout_sources)}\n"
    )


async def run_plan_stage(
    request: RunRequest,
    runtime: ResearchRuntime,
    *,
    cancel_event: asyncio.Event | None = None,
) -> ResearchPlan:
    """Execute Stage 1 (Scout Probe + Grounded Plan + DeliverableRubric, or restore on resume)."""
    runtime.check_cancelled(cancel_event)
    if request.resume and runtime.store.has_stage("plan"):
        cached = runtime.store.read_json("artifacts/plan.json")
        if cached:
            plan = ResearchPlan.model_validate(cached)
            logger.info("[plan] resumed lang={} queries={}", plan.report_language, len(plan.initial_queries))
            runtime.events.emit(
                "plan_ready",
                stage="plan",
                payload={
                    "resumed": True,
                    "dimensions": plan.dimensions,
                    "queries": len(plan.initial_queries),
                    "rubric_items": len(plan.rubric.items),
                },
            )
            return plan

    t0 = time.perf_counter()
    logger.info("[plan] started depth={}", request.depth)
    runtime.events.emit("stage_started", stage="plan", payload={"depth": request.depth})
    _scout_queries, scout_sources = await _run_scout_probe(request, runtime)
    runtime.check_cancelled(cancel_event)

    target_queries = _WAVE1_COUNT.get(request.depth, 12)
    user_prompt = _build_plan_user_prompt(
        request, target_queries, scout_sources, runtime.toolkit.format_adapter_catalog()
    )

    call = await runtime.router.run_structured(
        "lead",
        stage="plan",
        system_prompt=load_prompt("plan"),
        user_prompt=user_prompt,
        output_type=ResearchPlan,
        max_tokens_override=3584,
    )
    plan = call.output
    if request.language is not None and plan.report_language != request.language:
        plan = plan.model_copy(update={"report_language": request.language})

    elapsed = round(time.perf_counter() - t0, 2)
    runtime.stage_durations["plan"] = elapsed
    runtime.store.write_json("artifacts/plan.json", plan.model_dump(mode="json"))
    artifacts = ["artifacts/plan.json"]
    if scout_sources:
        artifacts.insert(0, "artifacts/scout_results.json")
    runtime.store.mark_stage_done(
        StageReceipt(
            stage="plan",
            status="complete",
            duration_seconds=elapsed,
            artifacts=artifacts,
            metadata={
                "report_language": plan.report_language,
                "dimensions": len(plan.dimensions),
                "initial_queries": len(plan.initial_queries),
                "rubric_items": len(plan.rubric.items),
                "discovered_entities": len(plan.discovered_entities),
                "scout_sources": len(scout_sources),
                "has_brief": not plan.brief.is_empty,
            },
        )
    )
    runtime.events.emit(
        "plan_ready",
        stage="plan",
        payload={
            "resumed": False,
            "report_language": plan.report_language,
            "dimensions": plan.dimensions,
            "queries": len(plan.initial_queries),
            "rubric_items": len(plan.rubric.items),
            "discovered_entities": plan.discovered_entities[:10],
            "duration_seconds": elapsed,
        },
    )
    logger.info(
        "[plan] completed lang={} queries={} scout_sources={} elapsed={:.2f}s",
        plan.report_language,
        len(plan.initial_queries),
        len(scout_sources),
        elapsed,
    )
    runtime.events.emit("stage_completed", stage="plan", payload={"duration_seconds": elapsed})
    return plan


__all__ = ["detect_default_language", "run_plan_stage"]
