"""Stage 3a: Post-evidence SynthesisBlueprint architect."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from loguru import logger

from innoresearcher.core.models import EvidenceCard, StageReceipt
from innoresearcher.core.writing.writing_rules import format_rhetorical_brief
from innoresearcher.research.context_budget import (
    partition_eligible_cards,
    prompt_char_budget,
    render_cards_progressive,
)
from innoresearcher.research.prompts import load_prompt
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import (
    ResearchPlan,
    RhetoricalBrief,
    RunRequest,
    SynthesisBlueprint,
)


def _render_card_inventory(
    cards: list[EvidenceCard],
    citation_reg: dict[str, dict[str, Any]],
    *,
    char_budget: int,
) -> str:
    def _full(card: EvidenceCard) -> str:
        info = citation_reg.get(card.source_id, {})
        fam = str(info.get("source_family_id") or card.source_id)[:28]
        title = str(info.get("title") or "")[:70]
        facts = "; ".join(card.key_facts[:3])
        metrics = "; ".join(card.quantitative_metrics[:2])
        counter = card.counter_evidence[0][:120] if card.counter_evidence else ""
        dims = ", ".join(card.dimension_tags[:3])
        return (
            f"- [S:{card.source_id}] ({card.relevance}/{card.evidence_kind}, fam={fam}) "
            f"Title: {title} | Dims: {dims} | Facts: {facts}"
            + (f" | Metrics: {metrics}" if metrics else "")
            + (f" | Counter: {counter}" if counter else "")
        )

    def _compact(card: EvidenceCard) -> str:
        info = citation_reg.get(card.source_id, {})
        title = str(info.get("title") or "")[:50]
        dims = ", ".join(card.dimension_tags[:2])
        first_fact = card.key_facts[0][:90] if card.key_facts else ""
        first_metric = card.quantitative_metrics[0][:60] if card.quantitative_metrics else ""
        return (
            f"- [S:{card.source_id}] ({card.relevance}/{card.evidence_kind}) "
            f"{title} [{dims}] {first_fact}"
            + (f" | {first_metric}" if first_metric else "")
        )

    return render_cards_progressive(
        cards,
        full_fn=_full,
        compact_fn=_compact,
        char_budget=char_budget,
        empty_text="(No cards available)",
    )


def merge_rhetorical_brief(
    plan_brief: RhetoricalBrief,
    blueprint_brief: RhetoricalBrief,
) -> RhetoricalBrief:
    """Prefer Stage 3a's evidence-informed phrasing while inheriting fields left blank from Stage 1."""
    return RhetoricalBrief(
        field_axis=blueprint_brief.field_axis.strip() or plan_brief.field_axis.strip(),
        tenor_profile=blueprint_brief.tenor_profile.strip() or plan_brief.tenor_profile.strip(),
        mode_genre=blueprint_brief.mode_genre.strip() or plan_brief.mode_genre.strip(),
    )


def allocate_section_budgets(
    blueprint: SynthesisBlueprint,
    plan: ResearchPlan,
    depth: str = "standard",  # noqa: ARG001 — kept clean for callers; only explicit target bounds length
) -> SynthesisBlueprint:
    """Renumber sections, remap ``shared_topics.lead_section_id``, and assign explicit-target budgets."""
    has_target = plan.explicit_char_target is not None
    total_budget = plan.explicit_char_target or 0
    policy: Any = "explicit_target" if has_target else "disabled"
    weight_sum = sum(max(0.2, sec.weight) for sec in blueprint.sections) or 1.0
    id_map = {sec.section_id: f"sec_{idx:02d}" for idx, sec in enumerate(blueprint.sections, start=1)}
    updated_sections = [
        sec.model_copy(
            update={
                "section_id": id_map[sec.section_id],
                "level": 2,
                "char_budget": (
                    max(1200, int(total_budget * (max(0.2, sec.weight) / weight_sum)))
                    if has_target
                    else 0
                ),
            }
        )
        for sec in blueprint.sections
    ]
    remapped_shared = [
        item.model_copy(update={"lead_section_id": id_map[item.lead_section_id]})
        for item in blueprint.shared_topics
        if item.lead_section_id in id_map
    ]
    return blueprint.model_copy(
        update={"length_policy": policy, "sections": updated_sections, "shared_topics": remapped_shared}
    )


def _format_rubric_for_synthesize(plan: ResearchPlan) -> str:
    if not plan.rubric.items and not plan.rubric.required_tables:
        return "(No explicit rubric items.)"
    lines: list[str] = []
    if plan.rubric.selection_needed:
        lines.append(f"- SELECTION GOAL: {plan.rubric.selection_goal}")
    if plan.rubric.required_tables:
        lines.append(f"- REQUIRED TABLES: {'; '.join(plan.rubric.required_tables)}")
    for item in plan.rubric.items:
        lines.append(f"- [{item.rubric_id}] ({item.kind}): {item.requirement}")
    return "\n".join(lines)


async def run_synthesize_stage(
    request: RunRequest,
    plan: ResearchPlan,
    cards: list[EvidenceCard],
    runtime: ResearchRuntime,
    *,
    cancel_event: asyncio.Event | None = None,
) -> SynthesisBlueprint:
    """Execute Stage 3a post-evidence blueprint synthesis."""
    runtime.check_cancelled(cancel_event)
    if request.resume and runtime.store.has_stage("synthesize"):
        cached = runtime.store.read_json("artifacts/blueprint.json")
        if cached:
            bp = SynthesisBlueprint.model_validate(cached)
            logger.info("[synthesize] resumed sections={}", len(bp.sections))
            runtime.events.emit(
                "outline_ready",
                stage="synthesize",
                payload={"resumed": True, "title": bp.report_title, "sections": len(bp.sections)},
            )
            return bp

    t0 = time.perf_counter()
    cfg = runtime.config.research
    lead_profile = runtime.config.models.lead
    logger.info("[synthesize] started cards={}", len(cards))
    runtime.events.emit("stage_started", stage="synthesize", payload={"cards": len(cards)})
    citation_reg = runtime.registry_store.to_citation_registry()
    eligible_cards, _demoted = partition_eligible_cards(cards, min_floor=12)
    char_budget = prompt_char_budget(lead_profile, share=0.50, lang=plan.report_language)
    inventory = _render_card_inventory(eligible_cards, citation_reg, char_budget=char_budget)

    brief_block = format_rhetorical_brief(
        field_axis=plan.brief.field_axis,
        tenor_profile=plan.brief.tenor_profile,
        mode_genre=plan.brief.mode_genre,
    )
    user_prompt = (
        f"[USER RESEARCH REQUEST]\n{request.query.strip()}\n\n"
        f"[REPORT LANGUAGE]: {plan.report_language}\n"
        + (f"\n{brief_block}\n\n" if brief_block else "")
        + f"[SECTION COUNT RANGE]: {cfg.min_sections} to {cfg.max_sections}\n"
        + "[STAGE 2 RETRIEVAL DIMENSIONS (coverage tags only — merge freely into cohesive reader sections; do NOT map 1-to-1 as chapters)]: "
        + f"{', '.join(plan.dimensions)}\n"
        + (f"[DISCOVERED ENTITIES]: {', '.join(plan.discovered_entities[:12])}\n" if plan.discovered_entities else "")
        + f"[DELIVERABLE RUBRIC (bind every rubric_id to an owning section)]\n{_format_rubric_for_synthesize(plan)}\n\n"
        + f"[EVIDENCE CARD INVENTORY ({len(eligible_cards)} eligible of {len(cards)} cards)]:\n{inventory}\n"
    )

    call = await runtime.router.run_structured(
        "lead",
        stage="synthesize",
        system_prompt=load_prompt("synthesize"),
        user_prompt=user_prompt,
        output_type=SynthesisBlueprint,
        retries=1,
        max_tokens_override=min(8192, lead_profile.max_output_tokens),
    )
    refined = call.output.model_copy(
        update={"brief": merge_rhetorical_brief(plan.brief, call.output.brief)}
    )
    blueprint = allocate_section_budgets(refined, plan, request.depth)

    elapsed = round(time.perf_counter() - t0, 2)
    runtime.stage_durations["synthesize"] = elapsed
    runtime.store.write_json("artifacts/blueprint.json", blueprint.model_dump(mode="json"))
    runtime.store.mark_stage_done(
        StageReceipt(
            stage="synthesize",
            status="complete",
            duration_seconds=elapsed,
            artifacts=["artifacts/blueprint.json"],
            metadata={
                "report_title": blueprint.report_title,
                "sections": len(blueprint.sections),
                "shared_topics": len(blueprint.shared_topics),
                "has_brief": not blueprint.brief.is_empty,
            },
        )
    )
    runtime.events.emit(
        "outline_ready",
        stage="synthesize",
        payload={
            "resumed": False,
            "title": blueprint.report_title,
            "sections": [s.title for s in blueprint.sections],
            "duration_seconds": elapsed,
        },
    )
    logger.info(
        "[synthesize] completed sections={} shared_topics={} elapsed={:.2f}s",
        len(blueprint.sections), len(blueprint.shared_topics), elapsed,
    )
    runtime.events.emit("stage_completed", stage="synthesize", payload={"duration_seconds": elapsed})
    return blueprint


__all__ = [
    "allocate_section_budgets",
    "merge_rhetorical_brief",
    "run_synthesize_stage",
]
