"""Stage 4: Parallel ReAct section writer with partitioned evidence and gap search."""

from __future__ import annotations

import asyncio
import re
import time
from typing import Any

from loguru import logger
from pydantic_ai import UsageLimits
from pydantic_ai.capabilities import ProcessHistory

from innoresearcher.config import RoleProfile
from innoresearcher.core.logging import summarize_error
from innoresearcher.core.models import EvidenceCard, StageReceipt
from innoresearcher.core.sources.output_filter import filter_output_markdown
from innoresearcher.core.writing.citations import normalize_draft_citations
from innoresearcher.core.writing.heading_levels import (
    heading_marker,
    strip_colliding_section_headings,
)
from innoresearcher.core.writing.length_budget import length_instruction
from innoresearcher.core.writing.writing_rules import format_rhetorical_brief
from innoresearcher.research.context_budget import prompt_char_budget
from innoresearcher.research.prompts import writer_system_prompt
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import (
    EvidenceAllocation,
    ResearchPlan,
    RunRequest,
    SectionSpec,
    SynthesisBlueprint,
)
from innoresearcher.research.stages.write_sequential import (
    filter_delta_supporting_cards,
    partition_cards_for_section,
    run_sections_sequential,
)
from innoresearcher.research.stages.write_state import (
    build_read_source_compactor,
    render_partitioned_cards,
)
from innoresearcher.research.stages.write_tools import SectionWriteState, build_writer_tools

_SEC_ID_REF_RE = re.compile(r"(?<![A-Za-z0-9_])sec_\d{2}(?![A-Za-z0-9_])")


def section_display_labels(blueprint: SynthesisBlueprint, lang: str = "en") -> dict[str, str]:
    """Map internal ``sec_XX`` IDs to reader-facing labels (``第1节`` / ``Section 1``)."""
    is_zh = (lang or "").strip().lower().startswith("zh")
    return {
        sec.section_id: (f"第{idx}节" if is_zh else f"Section {idx}")
        for idx, sec in enumerate(blueprint.sections, 1)
    }


def format_report_flow(blueprint: SynthesisBlueprint, current_section_id: str, *, lang: str = "en") -> str:
    """Render a compact 1-line-per-section blueprint flow using reader-facing section labels."""
    if len(blueprint.sections) <= 1:
        return ""
    labels = section_display_labels(blueprint, lang)
    lines = ["[REPORT FLOW (maintain smooth cross-section continuity; do NOT repeat other sections' territory)]"]
    for sec in blueprint.sections:
        tag = " [CURRENT SECTION]" if sec.section_id == current_section_id else ""
        lines.append(f"- {labels[sec.section_id]}: {sec.title}{tag} -> {sec.reader_question}")
    return "\n".join(lines)


def _replace_section_ids(text: str, labels: dict[str, str]) -> str:
    return _SEC_ID_REF_RE.sub(lambda m: labels.get(m.group(0), m.group(0)), text)


def _format_shared_topics(section: SectionSpec, blueprint: SynthesisBlueprint, labels: dict[str, str]) -> str:
    if not blueprint.shared_topics:
        return ""
    lines = ["[SHARED TOPIC OWNERSHIP]"]
    for item in blueprint.shared_topics:
        if item.lead_section_id == section.section_id:
            lines.append(f"- YOU ARE LEAD for '{item.topic}': explain thoroughly here.")
        else:
            rule = item.brief_reminder_rule or "Recall briefly in one phrase without re-explaining."
            owner = labels.get(item.lead_section_id, item.lead_section_id)
            lines.append(f"- Owned by {owner} for '{item.topic}': {rule}")
    return "\n".join(lines)


def _assigned_rubric_lines(section: SectionSpec, plan: ResearchPlan) -> list[str]:
    if not section.assigned_rubric_ids or not plan.rubric.items:
        return []
    wanted = set(section.assigned_rubric_ids)
    return [
        f"- [{item.rubric_id}] ({item.kind}): {item.requirement}"
        for item in plan.rubric.items
        if item.rubric_id in wanted
    ]


def _dual_track_blocks(section: SectionSpec, *, has_prior: bool = False) -> list[str]:
    blocks: list[str] = []
    if section.established_points:
        lines = "\n".join(f"- {pt}" for pt in section.established_points)
        ep_tag = (
            "[ESTABLISHED POINTS TO GROUND (points already covered in the prior manuscript are complete; cover only what is new here)]"
            if has_prior
            else "[ESTABLISHED POINTS TO GROUND (InfoRecall)]"
        )
        blocks.append(f"{ep_tag}\n{lines}")
    if section.analytical_questions:
        lines = "\n".join(f"- {q}" for q in section.analytical_questions)
        blocks.append(
            "[ANALYTICAL QUESTIONS TO RESOLVE (Analysis — reason from evidence without forcing predetermined conclusions)]\n"
            f"{lines}"
        )
    return blocks


def build_section_user_prompt(
    *,
    request: RunRequest,
    plan: ResearchPlan,
    blueprint: SynthesisBlueprint,
    section: SectionSpec,
    primary_cards: list[EvidenceCard],
    supporting_cards: list[EvidenceCard] | None = None,
    citation_reg: dict[str, dict[str, Any]],
    lead_profile: RoleProfile | None = None,
    char_budget: int | None = None,
    available_adapters: list[str] | None = None,
    full_text_ids: set[str] | None = None,
    report_flow: str = "",
    prior_manuscript: str = "",
    sequential: bool = False,
) -> str:
    """Assemble per-section dynamic user prompt (keeping system_prompt 100% static)."""
    len_guide = length_instruction(section.char_budget, lang=plan.report_language, policy=blueprint.length_policy)
    labels = section_display_labels(blueprint, plan.report_language)
    conventions = "\n".join(f"- {_replace_section_ids(c, labels)}" for c in blueprint.global_conventions)
    shared = _format_shared_topics(section, blueprint, labels)
    rubric_lines = _assigned_rubric_lines(section, plan)
    children = ", ".join(section.child_headings) or "(none — write directly under section heading)"
    card_budget = (
        char_budget
        if char_budget is not None
        else (prompt_char_budget(lead_profile, share=0.35, lang=plan.report_language) if lead_profile is not None else 50_000)
    )

    brief_block = format_rhetorical_brief(**blueprint.brief.model_dump())
    parts = [
        f"[OVERALL REPORT TITLE]: {blueprint.report_title}",
        f"[USER QUESTION]: {request.query.strip()}",
        *([brief_block] if brief_block else []),
        *([prior_manuscript] if prior_manuscript else []),
        *([report_flow] if report_flow else []),
        f"[ASSIGNED SECTION]: {labels.get(section.section_id, section.section_id)} — {section.title}",
        f"[READER QUESTION TO ANSWER FIRST]: {section.reader_question}",
        f"[ASSIGNED CHILD HEADINGS (exact titles)]: {children}",
    ]
    if rubric_lines:
        parts.append("[ASSIGNED DELIVERABLE RUBRIC ITEMS (must satisfy)]\n" + "\n".join(rubric_lines))
    parts.extend(_dual_track_blocks(section, has_prior=bool(sequential and prior_manuscript)))
    if section.presentation_guidance:
        parts.append(f"[PRESENTATION GUIDANCE]: {section.presentation_guidance}")
    if len_guide:
        parts.append(f"[LENGTH GUIDANCE]: {len_guide}")
    if conventions:
        parts.append(f"[GLOBAL CONVENTIONS]\n{conventions}")
    if shared:
        parts.append(shared)
    parts.extend(
        render_partitioned_cards(
            primary_cards, supporting_cards or [], citation_reg,
            char_budget=card_budget, full_text_ids=full_text_ids,
        )
    )
    if available_adapters:
        parts.append(f"[AVAILABLE ADAPTERS FOR `investigate_gap`]: {', '.join(available_adapters)}")
    prior_clause = ", continuing cleanly from `[MANUSCRIPT WRITTEN SO FAR]`," if sequential and prior_manuscript else ","
    parts.append(
        "Draft subsection by subsection via `write_section_part` (call `read_source` only on `full_text` cards; "
        f"`snippet_only` cards carry no extra text){prior_clause} watch the trailing `[NAV]` reserve, then call `finalize_section`."
        if sequential
        else "Draft incrementally via `write_section_part` (call `read_source` only on `full_text` cards; "
        "`snippet_only` cards carry no extra text), watch the trailing `[NAV]` reserve, then call `finalize_section`."
    )
    return "\n\n".join(parts)


async def _fallback_direct_write(
    *,
    state: SectionWriteState,
    system_prompt: str,
    user_prompt: str,
    runtime: ResearchRuntime,
) -> str:
    """Tool-free safety net when a section ends with an empty buffer."""
    fallback_prompt = (
        user_prompt
        + "\n\n[FALLBACK DIRECT OUTPUT]\nOutput the complete Markdown body for this section directly "
        f"(starting with `{heading_marker(state.section.level)} {state.section.title}`), "
        "using ONLY registered `[S:<12hex>]` markers. No References section."
    )
    res = await runtime.router.run_text(
        "lead", stage=f"write_fallback:{state.section.section_id}",
        system_prompt=system_prompt, user_prompt=fallback_prompt, retries=1,
    )
    cleaned = filter_output_markdown(
        normalize_draft_citations(res.output),
        allowed_source_ids=state.citation_registry.keys(),
        stage=f"write_fallback:{state.section.section_id}",
    ).markdown
    cleaned = strip_colliding_section_headings(
        cleaned, title=state.section.title, section_level=state.section.level, keep_first_heading=True,
    )
    marker = heading_marker(state.section.level)
    if not cleaned.lstrip().startswith(marker):
        cleaned = f"{marker} {state.section.title}\n\n{cleaned}"
    state.draft_buffer = cleaned.strip() + "\n"
    state.finalized = True
    state.persist_buffer()
    return state.draft_buffer


def _try_resume_section(runtime: ResearchRuntime, section_id: str) -> str | None:
    """Return finalized section markdown on resume; ignore partial drafts left by interrupted runs."""
    draft_path = runtime.store.path("sections", f"{section_id}.md")
    done_path = runtime.store.path("sections", f"{section_id}.done")
    if not draft_path.is_file() or not (done_path.is_file() or runtime.store.has_stage("write")):
        return None
    existing = runtime.store.read_text(f"sections/{section_id}.md").strip()
    return existing if len(existing) >= 120 else None


async def write_one_section(
    *,
    request: RunRequest,
    plan: ResearchPlan,
    blueprint: SynthesisBlueprint,
    section: SectionSpec,
    cards: list[EvidenceCard],
    citation_reg: dict[str, dict[str, Any]],
    runtime: ResearchRuntime,
    allocation: EvidenceAllocation | None = None,
    report_flow: str = "",
    sequential: bool = False,
    prior_manuscript: str = "",
    prior_cited_families: frozenset[str] = frozenset(),
    cancel_event: asyncio.Event | None = None,
) -> tuple[str, str]:
    """Run one isolated ReAct writer for ``section`` and return ``(section_id, markdown)``."""
    runtime.check_cancelled(cancel_event)
    draft_path = runtime.store.path("sections", f"{section.section_id}.md")
    done_path = runtime.store.path("sections", f"{section.section_id}.done")
    if request.resume and (existing := _try_resume_section(runtime, section.section_id)):
        logger.info("[write] section={} resumed chars={}", section.section_id, len(existing))
        return section.section_id, existing

    done_path.unlink(missing_ok=True)
    runtime.events.emit("section_started", stage="write", payload={"section_id": section.section_id, "title": section.title})
    primary_cards, supporting_cards = partition_cards_for_section(section, cards, allocation)
    if sequential and prior_cited_families:
        supporting_cards = filter_delta_supporting_cards(
            supporting_cards, prior_cited_families=prior_cited_families, citation_reg=citation_reg
        )
    cfg = runtime.config.research
    assigned_ids = tuple(dict.fromkeys(c.source_id for c in primary_cards))
    full_text_ids = {c.source_id for c in (*primary_cards, *supporting_cards) if runtime.toolkit.has_full_text(c.source_id)}
    state = SectionWriteState(
        section=section, blueprint=blueprint, report_language=plan.report_language,
        citation_registry=dict(citation_reg), toolkit=runtime.toolkit, all_cards=cards,
        draft_path=draft_path, events=runtime.events, assigned_rubric_lines=_assigned_rubric_lines(section, plan),
        max_revisions=cfg.writer_max_revisions, max_gap_searches=cfg.writer_max_gap_searches,
        max_steps=cfg.writer_max_steps, assigned_source_ids=assigned_ids, full_text_ids=full_text_ids,
        prior_cited_families=prior_cited_families, sequential_mode=sequential, has_prior_manuscript=bool(prior_manuscript),
    )
    allow_gap = cfg.writer_max_gap_searches > 0
    system_prompt = writer_system_prompt(plan.report_language, sequential=sequential)
    user_prompt = build_section_user_prompt(
        request=request, plan=plan, blueprint=blueprint, section=section,
        primary_cards=primary_cards, supporting_cards=supporting_cards, citation_reg=citation_reg,
        lead_profile=runtime.config.models.lead,
        available_adapters=runtime.toolkit.available_adapter_ids() if allow_gap else None,
        full_text_ids=full_text_ids, report_flow=report_flow,
        prior_manuscript=prior_manuscript, sequential=sequential,
    )
    tools = build_writer_tools(allow_gap_search=allow_gap)
    compactor = ProcessHistory(build_read_source_compactor(runtime.config.models.lead, plan.report_language))
    limits = UsageLimits(request_limit=cfg.writer_max_steps)
    react_err = ""
    try:
        await runtime.router.run_text(
            "lead", stage=f"write:{section.section_id}", system_prompt=system_prompt, user_prompt=user_prompt,
            tools=tools, deps=state, retries=1, usage_limits=limits, capabilities=[compactor],
        )
    except Exception as exc:  # noqa: BLE001 — fail-open salvage preserves drafted buffer
        react_err = summarize_error(exc)
        has_draft = bool(state.draft_buffer.strip()) and state.parts_written > 0
        mode = "partial_salvage" if has_draft else "direct_write"
        logger.opt(exception=exc).warning("[write] section={} fallback mode={} reason=exception parts={} err={}", section.section_id, mode, state.parts_written, react_err)
        runtime.events.emit("section_fallback", stage="write", payload={"section_id": section.section_id, "mode": mode, "reason": "exception", "parts_written": state.parts_written, "error": react_err})

    if not state.draft_buffer.strip() or state.parts_written == 0:
        if not state.finalized:
            if not react_err:
                logger.warning("[write] section={} fallback mode=direct_write reason=empty_buffer parts={}", section.section_id, state.parts_written)
                runtime.events.emit("section_fallback", stage="write", payload={"section_id": section.section_id, "mode": "direct_write", "reason": "empty_buffer", "parts_written": state.parts_written, "error": ""})
            await _fallback_direct_write(state=state, system_prompt=system_prompt, user_prompt=user_prompt, runtime=runtime)
    elif not state.finalized:
        state.finalized = True
        state.persist_buffer()
    runtime.store.write_text(f"sections/{section.section_id}.done", "complete\n")

    cited_count = len(state.cited_source_ids())
    logger.info("[write] section={} completed chars={} sources={} reads={} revisions={}", section.section_id, len(state.draft_buffer), cited_count, state.read_calls, state.revisions)
    runtime.events.emit(
        "section_completed", stage="write",
        payload={
            "section_id": section.section_id, "title": section.title, "chars": len(state.draft_buffer),
            "sources_cited": cited_count, "read_calls": state.read_calls, "revisions": state.revisions,
            "gap_searches": state.gap_searches, "gap_new_sources": len(state.added_source_ids),
        },
    )
    return section.section_id, state.draft_buffer.strip()


async def run_write_stage(
    request: RunRequest,
    plan: ResearchPlan,
    blueprint: SynthesisBlueprint,
    cards: list[EvidenceCard],
    runtime: ResearchRuntime,
    *,
    allocation: EvidenceAllocation | None = None,
    cancel_event: asyncio.Event | None = None,
) -> dict[str, str]:
    """Write all body sections in ``blueprint`` (sequentially or in parallel)."""
    runtime.check_cancelled(cancel_event)
    t0 = time.perf_counter()
    write_mode = runtime.config.research.write_mode
    logger.info("[write] started sections={} mode={}", len(blueprint.sections), write_mode)
    runtime.events.emit("stage_started", stage="write", payload={"sections": len(blueprint.sections), "write_mode": write_mode})
    citation_reg = runtime.registry_store.to_citation_registry()
    before_sources = runtime.toolkit.all_sources()
    before_sig = (len(before_sources), sum(1 for s in before_sources.values() if s.has_full_text))
    def _dispatch(
        sec: SectionSpec,
        prior: str = "",
        fams: frozenset[str] = frozenset(),
        reg: dict[str, dict[str, Any]] | None = None,
    ) -> Any:
        return write_one_section(
            request=request, plan=plan, blueprint=blueprint, section=sec, cards=cards,
            citation_reg=citation_reg if reg is None else reg, runtime=runtime, allocation=allocation,
            report_flow=format_report_flow(blueprint, sec.section_id, lang=plan.report_language),
            sequential=(write_mode == "sequential"), prior_manuscript=prior, prior_cited_families=fams,
            cancel_event=cancel_event,
        )

    if write_mode == "sequential":
        prior_budget = prompt_char_budget(runtime.config.models.lead, share=0.35, lang=plan.report_language)
        pairs = await run_sections_sequential(
            blueprint.sections,
            citation_reg_fn=runtime.registry_store.to_citation_registry,
            prior_char_budget=prior_budget,
            write_section_fn=_dispatch,
        )
    else:
        pairs = await asyncio.gather(*(_dispatch(sec) for sec in blueprint.sections))
    after_sources = runtime.toolkit.all_sources()
    after_sig = (len(after_sources), sum(1 for s in after_sources.values() if s.has_full_text))
    if after_sig != before_sig:
        runtime.toolkit.write_sources_overview(runtime.store.path("sources", "sources_overview.md"))

    section_bodies = dict(pairs)
    elapsed = round(time.perf_counter() - t0, 2)
    runtime.stage_durations["write"] = elapsed
    runtime.store.mark_stage_done(
        StageReceipt(
            stage="write", status="complete", duration_seconds=elapsed,
            artifacts=[f"sections/{sid}.md" for sid in section_bodies],
            metadata={"sections_written": len(section_bodies), "write_mode": write_mode},
        )
    )
    logger.info("[write] completed sections={} elapsed={:.2f}s", len(section_bodies), elapsed)
    runtime.events.emit("stage_completed", stage="write", payload={"duration_seconds": elapsed, "sections_written": len(section_bodies)})
    return section_bodies


__all__ = [
    "build_section_user_prompt",
    "format_report_flow",
    "run_write_stage",
    "section_display_labels",
    "write_one_section",
]
