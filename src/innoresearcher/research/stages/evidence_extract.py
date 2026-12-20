"""Worker batch card extraction and live-matrix Lead gap-reflection helpers for Stage 2."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

from loguru import logger

from innoresearcher.core.logging import summarize_error
from innoresearcher.core.models import EvidenceCard
from innoresearcher.core.sources.citation_index import (
    project_evidence_sources,
    source_id_from_reference,
)
from innoresearcher.plugins.retrieval.fetcher import focus_extract_text
from innoresearcher.plugins.retrieval.toolkit import RetrievedSource
from innoresearcher.research.context_budget import (
    format_explicit_constraints,
    prompt_char_budget,
    render_cards_progressive,
    source_domain_label,
)
from innoresearcher.research.prompts import load_prompt
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import (
    CoverageMatrix,
    EvidenceCardBatch,
    GapAssessment,
    ResearchPlan,
)
from innoresearcher.research.stages.evidence_matrix import format_coverage_matrix

_MAX_EXTRACT_CHARS_PER_SOURCE = 4800


def record_source_focus_hints(
    focus_hints: dict[str, str],
    *,
    topic_summary: str,
    dimension: str,
    query_text: str,
    sources: Sequence[RetrievedSource],
) -> None:
    """Record retrieving query/dimension context per source for sharper BM25 slicing."""
    pieces = [p.strip() for p in (dimension, query_text, topic_summary) if p and p.strip()]
    hint = " ".join(pieces)[:320]
    if not hint:
        return
    for src in sources:
        prev = focus_hints.get(src.source_id, "")
        if not prev:
            focus_hints[src.source_id] = hint
        elif query_text and query_text.casefold() not in prev.casefold() and len(prev) < 360:
            focus_hints[src.source_id] = f"{prev} {query_text.strip()}"[:420]


def build_extract_prompt(
    batch: list[tuple[RetrievedSource, str, str]],
    plan: ResearchPlan,
    citation_reg: dict[str, dict[str, Any]],
    *,
    focus_hints: dict[str, str] | None = None,
) -> str:
    dims = ", ".join(plan.dimensions)
    entities = ", ".join(plan.discovered_entities[:12])
    constraints = format_explicit_constraints(plan)
    blocks = [
        f"[REPORT LANGUAGE]: {plan.report_language}",
        f"[TOPIC]: {plan.topic_summary}",
        f"[DIMENSIONS]: {dims}",
    ]
    if entities:
        blocks.append(f"[DISCOVERED ENTITIES]: {entities}")
    if constraints:
        blocks.append(f"[SCOPE & SOURCE CONSTRAINTS]\n{constraints}")
    blocks.append("")
    hints = focus_hints or {}
    for src, text, kind in batch:
        focus_query = hints.get(src.source_id) or plan.topic_summary
        focused = focus_extract_text(text, focus_query, _MAX_EXTRACT_CHARS_PER_SOURCE)
        sanitized = project_evidence_sources(focused, citation_reg)
        domain_tag = source_domain_label(src.url, src.adapter_id)
        blocks.append(
            f"### Source [S:{src.source_id}]\n"
            f"- Title: {src.title}\n"
            f"- Source Domain: {domain_tag}\n"
            f"- Published: {src.published or 'unknown'}\n"
            f"- Evidence Kind: {kind}\n"
            f"- Content:\n{sanitized}\n"
        )
    return "\n".join(blocks)


async def _extract_one_batch(
    batch: list[tuple[RetrievedSource, str, str]],
    plan: ResearchPlan,
    runtime: ResearchRuntime,
    citation_reg: dict[str, dict[str, Any]],
    focus_hints: dict[str, str] | None = None,
) -> list[EvidenceCard]:
    allowed_ids = {src.source_id for src, _, _ in batch}
    kind_by_id = {src.source_id: kind for src, _, kind in batch}
    prompt = build_extract_prompt(batch, plan, citation_reg, focus_hints=focus_hints)
    valid: list[EvidenceCard] = []
    seen_valid_ids: set[str] = set()
    failed = False
    try:
        res = await runtime.router.run_structured(
            "worker",
            stage="evidence_extract",
            system_prompt=load_prompt("evidence_extract"),
            user_prompt=prompt,
            output_type=EvidenceCardBatch,
            retries=1,
            max_tokens_override=3584,
        )
        for card in res.output.cards:
            norm_id = source_id_from_reference(card.source_id)
            if norm_id not in allowed_ids or norm_id in seen_valid_ids:
                continue
            seen_valid_ids.add(norm_id)
            valid.append(
                card.model_copy(
                    update={"source_id": norm_id, "evidence_kind": kind_by_id[norm_id]}
                )
            )
    except Exception as exc:  # noqa: BLE001
        failed = True
        logger.opt(exception=exc).warning(
            "[evidence_extract] batch failed size={} sources={} retry_single={} err={}",
            len(batch),
            ",".join(sorted(allowed_ids)),
            len(batch) > 1,
            summarize_error(exc),
        )
        valid = []
        seen_valid_ids = set()

    missing_items = [item for item in batch if item[0].source_id not in seen_valid_ids]
    if not missing_items:
        return valid
    if len(batch) == 1:
        if not failed:
            logger.warning(
                "[evidence_extract] source omitted by model source={}",
                next(iter(allowed_ids)),
            )
        return []
    nested = await asyncio.gather(
        *(_extract_one_batch([item], plan, runtime, citation_reg, focus_hints) for item in missing_items)
    )
    recovered = [card for group in nested for card in group]
    return [*valid, *recovered]


async def extract_cards_concurrent(
    items: list[tuple[RetrievedSource, str, str]],
    plan: ResearchPlan,
    runtime: ResearchRuntime,
    *,
    focus_hints: dict[str, str] | None = None,
) -> list[EvidenceCard]:
    """Concurrently extract ``EvidenceCard`` records in bounded multi-source batches."""
    if not items:
        return []
    batch_size = runtime.config.evidence.extract_batch_size
    citation_reg = runtime.registry_store.to_citation_registry()
    batches = [items[i : i + batch_size] for i in range(0, len(items), batch_size)]
    nested = await asyncio.gather(
        *(_extract_one_batch(b, plan, runtime, citation_reg, focus_hints) for b in batches)
    )
    cards: list[EvidenceCard] = []
    for group in nested:
        for card in group:
            if card.relevance == "low" and not card.key_facts and not card.quantitative_metrics:
                continue
            cards.append(card)
    return cards


def _format_gap_card_full(card: EvidenceCard) -> str:
    facts = "; ".join(card.key_facts[:3])
    metrics = "; ".join(card.quantitative_metrics[:2])
    dims = ", ".join(card.dimension_tags[:3])
    return (
        f"- [S:{card.source_id}] ({card.relevance}/{card.evidence_kind}) [{dims}] "
        f"Facts: {facts}" + (f" | Metrics: {metrics}" if metrics else "")
    )


def _format_gap_card_compact(card: EvidenceCard) -> str:
    dims = ", ".join(card.dimension_tags[:2])
    fact = card.key_facts[0][:100] if card.key_facts else ""
    metric = card.quantitative_metrics[0][:60] if card.quantitative_metrics else ""
    tail = f" {fact}" if fact else ""
    if metric:
        tail += f" | {metric}"
    return f"- [S:{card.source_id}] ({card.relevance}/{card.evidence_kind}) [{dims}]{tail}"


def format_cards_for_gap(cards: dict[str, EvidenceCard], *, char_budget: int = 60_000) -> str:
    """Format accumulated cards for GapCheck within the dynamic character budget."""
    return render_cards_progressive(
        list(cards.values()),
        full_fn=_format_gap_card_full,
        compact_fn=_format_gap_card_compact,
        char_budget=char_budget,
        empty_text="(No evidence cards extracted yet.)",
    )


def _format_rubric_for_gap(plan: ResearchPlan) -> str:
    if not plan.rubric.items and not plan.rubric.selection_needed:
        return "(No explicit deliverable rubric items.)"
    lines: list[str] = []
    if plan.rubric.selection_needed:
        lines.append(f"- SELECTION GOAL: {plan.rubric.selection_goal}")
    if plan.rubric.required_tables:
        lines.append(f"- REQUIRED TABLES: {'; '.join(plan.rubric.required_tables)}")
    for item in plan.rubric.items:
        lines.append(f"- [{item.rubric_id}] ({item.kind}): {item.requirement}")
    return "\n".join(lines)


async def run_gap_check(
    plan: ResearchPlan,
    matrix: CoverageMatrix,
    cards: dict[str, EvidenceCard],
    past_queries: list[str],
    runtime: ResearchRuntime,
    *,
    max_fetches: int | None = None,
    depth: str = "standard",
    saturation_ledger: str = "",
) -> GapAssessment:
    """Invoke ``lead`` to evaluate live coverage matrix, rubric, and saturation via VoI."""
    hunter_cap = runtime.config.evidence.react_gap_hunters
    fetch_cap = runtime.config.evidence.fetch_top_k_per_round if max_fetches is None else max_fetches
    char_budget = prompt_char_budget(
        runtime.config.models.lead, share=0.45, lang=plan.report_language
    )
    rendered_cards = format_cards_for_gap(cards, char_budget=char_budget)
    ledger_block = (
        f"[SATURATION & MARGINAL-GAIN LEDGER]\n{saturation_ledger}\n\n" if saturation_ledger else ""
    )
    user_prompt = (
        f"[TOPIC]: {plan.topic_summary}\n"
        f"[RESEARCH DEPTH STANDARD]: {depth}\n"
        f"[DELIVERABLE RUBRIC]:\n{_format_rubric_for_gap(plan)}\n\n"
        f"[LIVE COVERAGE MATRIX]:\n{format_coverage_matrix(matrix)}\n\n"
        + ledger_block
        + f"[AVAILABLE RETRIEVAL ADAPTERS (pick 1-2 per query)]\n"
        f"{runtime.toolkit.format_adapter_catalog()}\n\n"
        f"[ALREADY EXECUTED QUERIES]:\n"
        + "\n".join(f"- {q}" for q in past_queries[-28:])
        + f"\n\n[ACCUMULATED EVIDENCE CARDS ({len(cards)} total)]:\n{rendered_cards}\n\n"
        "Emit ONLY as many distinct followup_queries and source_ids_to_fetch as concrete unresolved "
        f"gaps, missing entities, or incomplete rubric/table cells genuinely require (zero padding; "
        f"per-round fetch budget: {fetch_cap}; hunter_targets at most {hunter_cap})."
    )
    res = await runtime.router.run_structured(
        "lead",
        stage="gap_check",
        system_prompt=load_prompt("gap_check"),
        user_prompt=user_prompt,
        output_type=GapAssessment,
        max_tokens_override=1792,
    )
    return res.output


__all__ = [
    "build_extract_prompt",
    "extract_cards_concurrent",
    "format_cards_for_gap",
    "record_source_focus_hints",
    "run_gap_check",
]
