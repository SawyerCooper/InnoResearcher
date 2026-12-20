"""Stage 3b: Concurrent semantic card-to-section allocation with deterministic fallback."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Sequence
from typing import Any

from loguru import logger

from innoresearcher.core.logging import summarize_error
from innoresearcher.core.models import EvidenceCard, StageReceipt
from innoresearcher.core.sources.citation_index import source_id_from_reference
from innoresearcher.research.context_budget import (
    card_priority_key,
    format_explicit_constraints,
    partition_eligible_cards,
    prompt_char_budget,
    source_domain_label,
)
from innoresearcher.research.prompts import load_prompt
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import (
    CardAssignmentBatch,
    EvidenceAllocation,
    ResearchPlan,
    RunRequest,
    SectionSpec,
    SynthesisBlueprint,
)


def _norm_tokens(values: Sequence[str]) -> set[str]:
    return {v.strip().casefold() for v in values if v and v.strip()}


def _fallback_section_for_card(
    card: EvidenceCard,
    sections: Sequence[SectionSpec],
    primary_by_section: dict[str, list[str]],
) -> str:
    card_dims = _norm_tokens(card.dimension_tags)
    best_sid = sections[0].section_id
    best_score = (-1, -1)
    for sec in sections:
        overlap = len(card_dims & _norm_tokens(sec.assigned_dimensions))
        load = len(primary_by_section.get(sec.section_id, ()))
        score = (overlap, -load)
        if score > best_score:
            best_score = score
            best_sid = sec.section_id
    return best_sid


def _apply_batch_assignments(
    batches_out: Sequence[CardAssignmentBatch],
    cards_by_id: dict[str, EvidenceCard],
    valid_sids: set[str],
    primary_by_section: dict[str, list[str]],
    supporting_by_section: dict[str, list[str]],
    unused_source_ids: list[str],
) -> set[str]:
    seen_cards: set[str] = set()
    for batch in batches_out:
        for item in batch.assignments:
            cid = source_id_from_reference(item.source_id)
            if cid not in cards_by_id or cid in seen_cards:
                continue
            seen_cards.add(cid)
            clean_secs = [
                sid
                for sid in dict.fromkeys(s.strip() for s in item.section_ids if s)
                if sid in valid_sids
            ][:3]
            if not clean_secs:
                unused_source_ids.append(cid)
                continue
            primary_by_section[clean_secs[0]].append(cid)
            for sup_sid in clean_secs[1:]:
                supporting_by_section[sup_sid].append(cid)
    return seen_cards


def merge_card_assignments(
    cards: Sequence[EvidenceCard],
    sections: Sequence[SectionSpec],
    batches_out: Sequence[CardAssignmentBatch],
    *,
    batches: int,
) -> EvidenceAllocation:
    """Merge Worker batch assignments with deterministic dimension/load fallback."""
    cards_by_id = {c.source_id: c for c in cards}
    valid_sids = {s.section_id for s in sections}
    primary_by_section: dict[str, list[str]] = {s.section_id: [] for s in sections}
    supporting_by_section: dict[str, list[str]] = {s.section_id: [] for s in sections}
    unused_source_ids: list[str] = []

    seen_cards = _apply_batch_assignments(
        batches_out,
        cards_by_id,
        valid_sids,
        primary_by_section,
        supporting_by_section,
        unused_source_ids,
    )

    fallback_count = 0
    for card in cards:
        if card.source_id in seen_cards:
            continue
        seen_cards.add(card.source_id)
        fallback_count += 1
        if card.relevance == "low" and not card.key_facts and not card.quantitative_metrics:
            unused_source_ids.append(card.source_id)
        elif sections:
            chosen_sid = _fallback_section_for_card(card, sections, primary_by_section)
            primary_by_section[chosen_sid].append(card.source_id)

    for sid in primary_by_section:
        primary_by_section[sid].sort(key=lambda cid: card_priority_key(cards_by_id[cid]))
    for sid in supporting_by_section:
        supporting_by_section[sid].sort(key=lambda cid: card_priority_key(cards_by_id[cid]))

    return EvidenceAllocation(
        primary_by_section=primary_by_section,
        supporting_by_section=supporting_by_section,
        unused_source_ids=unused_source_ids,
        fallback_count=fallback_count,
        batches=batches,
    )


def _format_card_line(
    card: EvidenceCard,
    citation_reg: dict[str, dict[str, Any]],
) -> str:
    info = citation_reg.get(card.source_id, {})
    title = str(info.get("title") or "")[:70]
    domain = source_domain_label(str(info.get("url") or ""), str(info.get("adapter_id") or ""))
    dims = ", ".join(card.dimension_tags[:3])
    facts = "; ".join(card.key_facts[:3])
    metric = "; ".join(card.quantitative_metrics[:2])
    return (
        f"- [S:{card.source_id}] ({card.evidence_kind}/{card.relevance}, {domain}) "
        f"[{dims}] {title} | {facts}" + (f" | {metric}" if metric else "")
    )


def _chunk_cards(
    cards: Sequence[EvidenceCard],
    citation_reg: dict[str, dict[str, Any]],
    plan: ResearchPlan,
    runtime: ResearchRuntime,
) -> tuple[list[list[str]], int]:
    worker = runtime.config.models.worker
    char_budget = prompt_char_budget(worker, share=0.30, lang=plan.report_language)
    out_cap = min(4096, worker.max_output_tokens)
    max_cards_per_batch = max(12, out_cap // 48)

    ordered = sorted(cards, key=card_priority_key)
    chunks: list[list[str]] = []
    current: list[str] = []
    current_chars = 0

    for card in ordered:
        line = _format_card_line(card, citation_reg)
        sep = 1 if current else 0
        if current and (
            len(current) >= max_cards_per_batch or current_chars + sep + len(line) > char_budget
        ):
            chunks.append(current)
            current = [line]
            current_chars = len(line)
        else:
            current.append(line)
            current_chars += sep + len(line)
    if current:
        chunks.append(current)
    return chunks, out_cap


def _format_sections_directory(sections: Sequence[SectionSpec]) -> str:
    blocks: list[str] = []
    for sec in sections:
        lines = [
            f"### {sec.section_id}: {sec.title}",
            f"- Reader question: {sec.reader_question}",
            f"- Dimensions: {', '.join(sec.assigned_dimensions) or '(none)'}",
            f"- Child headings: {'; '.join(sec.child_headings) or '(none)'}",
        ]
        if sec.established_points:
            lines.append(f"- Established points: {'; '.join(sec.established_points)}")
        if sec.analytical_questions:
            lines.append(f"- Analytical questions: {'; '.join(sec.analytical_questions)}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _allocation_payload(allocation: EvidenceAllocation, *, resumed: bool) -> dict[str, Any]:
    return {
        "resumed": resumed,
        "batches": allocation.batches,
        "primary_total": sum(len(v) for v in allocation.primary_by_section.values()),
        "supporting_links": sum(len(v) for v in allocation.supporting_by_section.values()),
        "unused_total": len(allocation.unused_source_ids),
        "fallback_count": allocation.fallback_count,
    }


def _persist_and_emit(
    allocation: EvidenceAllocation,
    runtime: ResearchRuntime,
    t0: float,
) -> EvidenceAllocation:
    elapsed = round(time.perf_counter() - t0, 2)
    runtime.stage_durations["evidence_allocate"] = elapsed
    runtime.store.write_json(
        "artifacts/evidence_allocation.json",
        allocation.model_dump(mode="json"),
    )
    payload = _allocation_payload(allocation, resumed=False)
    runtime.store.mark_stage_done(
        StageReceipt(
            stage="evidence_allocate",
            status="complete",
            duration_seconds=elapsed,
            artifacts=["artifacts/evidence_allocation.json"],
            metadata={k: v for k, v in payload.items() if k != "resumed"},
        )
    )
    logger.info(
        "[allocate] completed batches={} primary={} supporting={} unused={} fallback={} elapsed={:.2f}s",
        allocation.batches,
        payload["primary_total"],
        payload["supporting_links"],
        payload["unused_total"],
        allocation.fallback_count,
        elapsed,
    )
    runtime.events.emit("evidence_allocated", stage="evidence_allocate", payload=payload)
    runtime.events.emit(
        "stage_completed",
        stage="evidence_allocate",
        payload={"duration_seconds": elapsed},
    )
    return allocation


async def run_allocate_stage(
    request: RunRequest,
    plan: ResearchPlan,
    blueprint: SynthesisBlueprint,
    cards: list[EvidenceCard],
    runtime: ResearchRuntime,
    *,
    cancel_event: asyncio.Event | None = None,
) -> EvidenceAllocation:
    """Execute Stage 3b: map every card to primary/supporting sections or unused pool."""
    runtime.check_cancelled(cancel_event)
    if request.resume and runtime.store.has_stage("evidence_allocate"):
        cached = runtime.store.read_json("artifacts/evidence_allocation.json")
        if cached:
            alloc = EvidenceAllocation.model_validate(cached)
            logger.info("[allocate] resumed batches={} fallback={}", alloc.batches, alloc.fallback_count)
            runtime.events.emit(
                "evidence_allocated",
                stage="evidence_allocate",
                payload=_allocation_payload(alloc, resumed=True),
            )
            return alloc

    t0 = time.perf_counter()
    logger.info("[allocate] started cards={} sections={}", len(cards), len(blueprint.sections))
    runtime.events.emit(
        "stage_started",
        stage="evidence_allocate",
        payload={"cards": len(cards), "sections": len(blueprint.sections)},
    )

    if not cards:
        return _persist_and_emit(EvidenceAllocation(), runtime, t0)

    eligible_cards, demoted_low = partition_eligible_cards(cards, min_floor=12)
    demoted_ids = [c.source_id for c in demoted_low]

    if len(blueprint.sections) == 1:
        sec_id = blueprint.sections[0].section_id
        ordered_ids = [c.source_id for c in sorted(eligible_cards, key=card_priority_key)]
        single = EvidenceAllocation(
            primary_by_section={sec_id: ordered_ids},
            supporting_by_section={sec_id: []},
            unused_source_ids=demoted_ids,
            fallback_count=0,
            batches=0,
        )
        return _persist_and_emit(single, runtime, t0)

    citation_reg = runtime.registry_store.to_citation_registry()
    chunks, out_cap = _chunk_cards(eligible_cards, citation_reg, plan, runtime)
    sections_dir = _format_sections_directory(blueprint.sections)
    constraints = format_explicit_constraints(plan)
    constraint_block = f"[SCOPE & SOURCE CONSTRAINTS]\n{constraints}\n\n" if constraints else ""
    system_prompt = load_prompt("evidence_allocate")

    coros = [
        runtime.router.run_structured(
            "worker",
            stage="evidence_allocate",
            system_prompt=system_prompt,
            user_prompt=(
                f"[REPORT TITLE]: {blueprint.report_title}\n"
                f"[REPORT LANGUAGE]: {plan.report_language}\n\n"
                f"{constraint_block}"
                f"[SECTIONS]\n{sections_dir}\n\n"
                f"[EVIDENCE CARDS ({len(chunk_lines)} in batch)]\n"
                + "\n".join(chunk_lines)
            ),
            output_type=CardAssignmentBatch,
            retries=1,
            max_tokens_override=out_cap,
        )
        for chunk_lines in chunks
    ]
    results = await asyncio.gather(*coros, return_exceptions=True)
    for idx, (chunk_lines, res) in enumerate(zip(chunks, results, strict=True), start=1):
        if isinstance(res, asyncio.CancelledError):
            raise res
        if isinstance(res, Exception):
            logger.opt(exception=res).warning(
                "[allocate] batch {}/{} failed cards={} err={}",
                idx,
                len(chunks),
                len(chunk_lines),
                summarize_error(res),
            )
    runtime.check_cancelled(cancel_event)

    batches_out = [res.output for res in results if not isinstance(res, BaseException)]
    allocation = merge_card_assignments(
        eligible_cards,
        blueprint.sections,
        batches_out,
        batches=len(chunks),
    )
    if demoted_ids:
        allocation = allocation.model_copy(
            update={"unused_source_ids": [*allocation.unused_source_ids, *demoted_ids]}
        )
    return _persist_and_emit(allocation, runtime, t0)


__all__ = [
    "merge_card_assignments",
    "run_allocate_stage",
]
