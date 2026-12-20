"""Stage 5: Citation-preserving Diff-Patch Global Editor and deterministic report assembly."""

from __future__ import annotations

import asyncio
import re
import time
from typing import Any

from loguru import logger
from pydantic_ai.exceptions import OutputTokenLimitExceeded

from innoresearcher.core.logging import summarize_error
from innoresearcher.core.metrics import compute_report_metrics
from innoresearcher.core.models import ReportMetrics, StageReceipt
from innoresearcher.core.sources.citation_index import SOURCE_CITE_RE
from innoresearcher.core.sources.output_filter import filter_output_markdown
from innoresearcher.core.writing.assembler import assemble_report_body, drop_bodyless_headings
from innoresearcher.core.writing.citations import CitationResolver, normalize_draft_citations
from innoresearcher.core.writing.report_sanitize import strip_internal_identifiers
from innoresearcher.core.writing.writing_rules import format_rhetorical_brief
from innoresearcher.research.context_budget import clip_head_tail, prompt_char_budget
from innoresearcher.research.prompts import load_prompt
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import (
    GlobalEditPlan,
    ResearchPlan,
    RunRequest,
    SynthesisBlueprint,
)
from innoresearcher.research.stages.editor_patch import apply_safe_targeted_edits

_SECTION_ID_REF_RE = re.compile(r"\bsec_\d+\b")


def _framing_headers(lang: str) -> tuple[str, str]:
    if lang == "zh":
        return "## 执行摘要", "## 结论与建议"
    return "## Executive Summary", "## Conclusion and Implications"


def _sanitize_framing_heading(candidate: str, fallback: str) -> str:
    clean = " ".join((candidate or "").split()).lstrip("#").strip()
    lower = clean.casefold()
    if not (2 <= len(clean) <= 80) or "http://" in lower or "https://" in lower or "[s:" in lower:
        return fallback
    return f"## {clean}"


def _replace_section_refs(text: str, title_by_id: dict[str, str]) -> str:
    if not text or not title_by_id:
        return text
    return _SECTION_ID_REF_RE.sub(lambda m: title_by_id.get(m.group(0), m.group(0)), text)


def _build_editor_user_prompt(
    *,
    request: RunRequest,
    plan: ResearchPlan,
    blueprint: SynthesisBlueprint,
    body_for_llm: str,
) -> str:
    brief_block = format_rhetorical_brief(**blueprint.brief.model_dump())
    title_by_id = {sec.section_id: sec.title.strip() for sec in blueprint.sections if sec.title.strip()}
    section_list = "\n".join(f"- ## {sec.title}" for sec in blueprint.sections if sec.title.strip())
    conventions = "\n".join(
        f"- {_replace_section_refs(item.strip(), title_by_id)}"
        for item in blueprint.global_conventions
        if item.strip()
    )
    shared_notes = "\n".join(
        f"- {s.topic}: lead={title_by_id.get(s.lead_section_id, s.lead_section_id)} "
        f"({_replace_section_refs(s.brief_reminder_rule, title_by_id)})"
        for s in blueprint.shared_topics
    )
    rubric_notes = "\n".join(
        f"- [{item.rubric_id}] ({item.kind}): {item.requirement}"
        for item in plan.rubric.items
    )
    return (
        f"[USER REQUEST]\n{request.query.strip()}\n\n"
        f"[REPORT LANGUAGE]: {plan.report_language}\n"
        f"[DRAFT TITLE]: {blueprint.report_title}\n"
        + (f"\n{brief_block}\n" if brief_block else "")
        + (f"\n[BODY SECTION HEADINGS]\n{section_list}\n\n" if section_list else "\n")
        + (f"[DELIVERABLE RUBRIC (audit every rubric_id)]\n{rubric_notes}\n\n" if rubric_notes else "")
        + (
            f"[GLOBAL CONVENTIONS (canonical baseline for cross-section reconciliation)]\n{conventions}\n\n"
            if conventions
            else ""
        )
        + (f"[SHARED TOPICS]\n{shared_notes}\n\n" if shared_notes else "")
        + f"[ASSEMBLED DRAFT BODY]\n{body_for_llm}\n"
    )


def _preassemble_sections(
    blueprint: SynthesisBlueprint,
    section_bodies: dict[str, str],
    allowed_ids: set[str],
) -> str:
    outline_nodes = [
        {
            "node_id": sec.section_id,
            "level": sec.level,
            "title": sec.title,
            "is_writable": True,
            "group_index": idx,
        }
        for idx, sec in enumerate(blueprint.sections)
    ]
    indexed_bodies = {
        idx: section_bodies.get(sec.section_id, "")
        for idx, sec in enumerate(blueprint.sections)
    }
    raw_body = assemble_report_body(outline_nodes, indexed_bodies)
    body, _ = drop_bodyless_headings(raw_body)
    body = strip_internal_identifiers(normalize_draft_citations(body)).markdown
    return filter_output_markdown(body, allowed_source_ids=allowed_ids, stage="pre_editor").markdown


def _clean_framing_block(text: str, body_source_ids: set[str], stage: str) -> str:
    cleaned = strip_internal_identifiers(normalize_draft_citations(text)).markdown
    filtered = filter_output_markdown(cleaned, allowed_source_ids=body_source_ids, stage=stage).markdown
    # Strip any accidental leading heading if the LLM repeated "## Executive Summary".
    lines = filtered.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return "\n".join(lines).strip()


def _compose_with_framing(
    *,
    body: str,
    summary_block: str,
    conclusion_block: str,
    lang: str,
    opening_heading: str = "",
    closing_heading: str = "",
) -> tuple[str, str, str]:
    default_open, default_close = _framing_headers(lang)
    sum_header = _sanitize_framing_heading(opening_heading, default_open)
    conc_header = _sanitize_framing_heading(closing_heading, default_close)
    blocks: list[str] = []
    if summary_block:
        blocks.append(f"{sum_header}\n\n{summary_block}")
    blocks.append(body.strip())
    if conclusion_block:
        blocks.append(f"{conc_header}\n\n{conclusion_block}")
    return "\n\n".join(blocks).strip(), sum_header, conc_header


async def _request_edit_plan(
    runtime: ResearchRuntime,
    user_prompt: str,
) -> tuple[GlobalEditPlan | None, str]:
    """Run Stage 5 GlobalEditPlan with tool output and one pure-thinking retry on token overflow."""
    system_prompt = load_prompt("editor")
    max_out = min(8192, runtime.config.models.lead.max_output_tokens)
    last_err = ""
    for attempt in range(2):
        try:
            call = await runtime.router.run_structured(
                "lead",
                stage="editor",
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                output_type=GlobalEditPlan,
                retries=1,
                structured_mode="tool",
                max_tokens_override=max_out,
            )
            return call.output, ""
        except OutputTokenLimitExceeded as exc:
            last_err = summarize_error(exc, max_chars=200)
            logger.opt(exception=exc).warning(
                "[editor] thinking hit output token limit (attempt {}/2) err={}", attempt + 1, last_err
            )
        except Exception as exc:  # noqa: BLE001 — fail-open: ship clean pre-assembled report
            last_err = summarize_error(exc, max_chars=200)
            logger.opt(exception=exc).warning("[editor] global edit failed err={}", last_err)
            return None, last_err
    return None, last_err


async def run_editor_stage(
    request: RunRequest,
    plan: ResearchPlan,
    blueprint: SynthesisBlueprint,
    section_bodies: dict[str, str],
    runtime: ResearchRuntime,
    *,
    cancel_event: asyncio.Event | None = None,
) -> tuple[str, ReportMetrics]:
    """Run Stage 5 Global Editor + deterministic verification + CitationResolver assembly."""
    runtime.check_cancelled(cancel_event)
    t0 = time.perf_counter()
    logger.info("[editor] started sections={}", len(section_bodies))
    runtime.events.emit("stage_started", stage="editor", payload={})

    citation_reg = runtime.registry_store.to_citation_registry()
    allowed_ids = set(citation_reg.keys())
    pre_body = _preassemble_sections(blueprint, section_bodies, allowed_ids)
    metrics_before = compute_report_metrics(
        pre_body, citation_reg, report_language=plan.report_language
    )

    editor_budget = prompt_char_budget(
        runtime.config.models.lead, share=0.72, lang=plan.report_language
    )
    body_for_llm = clip_head_tail(pre_body, editor_budget)
    user_prompt = _build_editor_user_prompt(
        request=request, plan=plan, blueprint=blueprint, body_for_llm=body_for_llm
    )

    edit_plan, editor_error = await _request_edit_plan(runtime, user_prompt)

    final_title = blueprint.report_title
    patched_body = pre_body
    patch_audit: list[dict[str, Any]] = []
    rolled_back = False
    summary_block = ""
    conclusion_block = ""

    if edit_plan is not None:
        final_title = edit_plan.report_title.strip() or blueprint.report_title
        patched_body, patch_audit = apply_safe_targeted_edits(
            pre_body, edit_plan.targeted_edits, allowed_source_ids=allowed_ids
        )
        # Guard 4: framing blocks may only cite sources already grounded in the body.
        body_cited_ids = set(SOURCE_CITE_RE.findall(patched_body)) or allowed_ids
        summary_block = _clean_framing_block(edit_plan.executive_summary, body_cited_ids, "editor_summary")
        conclusion_block = _clean_framing_block(edit_plan.conclusion_markdown, body_cited_ids, "editor_conclusion")

        # Guard 5: non-regression check on patched body vs pre-assembled body.
        metrics_patched = compute_report_metrics(
            patched_body, citation_reg, report_language=plan.report_language
        )
        source_drop = (
            metrics_before.effective_unique_sources > 0
            and metrics_patched.effective_unique_sources < int(metrics_before.effective_unique_sources * 0.9)
        )
        precision_drop = (
            metrics_patched.citation_precision_structural < metrics_before.citation_precision_structural
        )
        if source_drop or precision_drop:
            patched_body = pre_body
            rolled_back = True
            logger.warning(
                "[editor] rolled back targeted patches sources={}->{} precision={}->{}",
                metrics_before.effective_unique_sources,
                metrics_patched.effective_unique_sources,
                metrics_before.citation_precision_structural,
                metrics_patched.citation_precision_structural,
            )

    combined_draft, open_header, close_header = _compose_with_framing(
        body=patched_body,
        summary_block=summary_block,
        conclusion_block=conclusion_block,
        lang=plan.report_language,
        opening_heading=edit_plan.opening_heading if edit_plan else "",
        closing_heading=edit_plan.closing_heading if edit_plan else "",
    )
    combined_draft, _ = drop_bodyless_headings(combined_draft)
    final_metrics = compute_report_metrics(
        combined_draft, citation_reg, report_language=plan.report_language
    )

    resolved = CitationResolver(report_language=plan.report_language).resolve(
        combined_draft, citation_reg
    )
    final_report = f"# {final_title}\n\n{resolved.body}\n\n{resolved.bibliography}\n"

    rubric_checks = [
        rc.model_dump(mode="json") for rc in (edit_plan.rubric_checks if edit_plan else [])
    ]
    elapsed = round(time.perf_counter() - t0, 2)
    runtime.stage_durations["editor"] = elapsed
    runtime.store.write_text("final_report.md", final_report)
    runtime.store.write_json("metrics.json", final_metrics.model_dump(mode="json"))
    runtime.store.write_json(
        "artifacts/editor_audit.json",
        {
            "editor_error": editor_error,
            "opening_heading": open_header,
            "closing_heading": close_header,
            "rolled_back_patches": rolled_back,
            "patches_applied": sum(1 for r in patch_audit if r["status"] == "applied"),
            "patches_rejected": sum(1 for r in patch_audit if r["status"] != "applied"),
            "rubric_checks": rubric_checks,
            "metrics_before": metrics_before.model_dump(mode="json"),
            "metrics_after": final_metrics.model_dump(mode="json"),
            "patches": patch_audit,
        },
    )
    runtime.store.mark_stage_done(
        StageReceipt(
            stage="editor",
            status="complete",
            duration_seconds=elapsed,
            artifacts=["final_report.md", "metrics.json", "artifacts/editor_audit.json"],
            metadata={
                "citation_precision": final_metrics.citation_precision_structural,
                "unique_sources": final_metrics.effective_unique_sources,
                "repetition_ratio": final_metrics.paragraph_repetition_ratio,
            },
        )
    )
    patches_applied = sum(1 for r in patch_audit if r["status"] == "applied")
    logger.info(
        "[editor] completed patches_applied={} rolled_back={} degraded={} elapsed={:.2f}s",
        patches_applied,
        rolled_back,
        bool(editor_error),
        elapsed,
    )
    runtime.events.emit(
        "editor_completed",
        stage="editor",
        payload={
            "duration_seconds": elapsed,
            "patches_applied": patches_applied,
            "rolled_back": rolled_back,
            "metrics": final_metrics.model_dump(mode="json"),
        },
    )
    runtime.events.emit("stage_completed", stage="editor", payload={"duration_seconds": elapsed})
    return final_report, final_metrics


__all__ = [
    "apply_safe_targeted_edits",
    "run_editor_stage",
]
