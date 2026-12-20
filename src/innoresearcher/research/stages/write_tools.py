"""Bounded, zero-KG ReAct tools for grounded incremental section writing."""

from __future__ import annotations

from typing import Any

from loguru import logger
from pydantic_ai import RunContext

from innoresearcher.core.logging import summarize_error
from innoresearcher.core.sources.citation_index import (
    project_evidence_sources,
    source_id_from_reference,
)
from innoresearcher.core.sources.output_filter import filter_output_markdown
from innoresearcher.core.writing.citations import normalize_draft_citations
from innoresearcher.core.writing.heading_levels import (
    demote_unassigned_headings,
    format_section_part,
    sanitize_revision_headings,
    strip_colliding_section_headings,
    titles_equivalent,
)
from innoresearcher.plugins.retrieval.fetcher import focus_extract_text
from innoresearcher.plugins.retrieval.toolkit import RetrievedSource
from innoresearcher.research.stages.write_state import (
    SectionWriteState,
    format_card_brief,
    merge_spans,
    next_unread_offset,
    rank_uncited_cards,
    span_overlap_ratio,
)

_READ_PAGE_CHARS = 6_000
_GAP_EXCERPT_CHARS = 2_200
_OVERLAP_REJECT_RATIO = 0.80


def _with_nav(ctx: RunContext[SectionWriteState], text: str) -> str:
    if ctx.deps.finalized:
        return text
    return f"{text}\n{ctx.deps.render_nav_footer(ctx.usage.requests)}"


def _check_read_budget(ctx: RunContext[SectionWriteState]) -> str:
    state = ctx.deps
    used = ctx.usage.requests
    remaining = max(0, state.max_steps - used)
    reserve = state.write_reserve()
    if remaining <= reserve:
        ready_to_close = state.parts_written > 0 and not state.missing_child_headings()
        action = "finalize_section" if ready_to_close else "write_section_part"
        return _with_nav(
            ctx,
            f"REJECTED: step reserve reached ({used}/{state.max_steps} used, {remaining} left, "
            f"{reserve} reserved to finish and finalize). Call {action} now.",
        )
    return ""


def _locate_excerpt_spans(raw_text: str, excerpt: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    cursor = 0
    for seg in (part.strip() for part in excerpt.split("\n\n[...]\n\n") if part.strip()):
        idx = raw_text.find(seg, cursor)
        if idx < 0:
            idx = raw_text.find(seg)
        if idx >= 0:
            spans.append((idx, idx + len(seg)))
            cursor = idx + len(seg)
    return spans or [(0, len(excerpt))]


def _slice_full_text(
    raw_text: str, clean_query: str, aligned_offset: int, existing: list[tuple[int, int]]
) -> tuple[str, list[tuple[int, int]], str, str]:
    if clean_query and aligned_offset == 0:
        excerpt = focus_extract_text(raw_text, clean_query, _READ_PAGE_CHARS)
        cand_spans = _locate_excerpt_spans(raw_text, excerpt)
        nxt = next_unread_offset(merge_spans(existing, cand_spans), len(raw_text), _READ_PAGE_CHARS)
        hint = f"\n[UNREAD] next_unread_offset={nxt}." if nxt is not None else "\n[END OF SOURCE]"
        return excerpt, cand_spans, hint, ""
    excerpt = raw_text[aligned_offset : aligned_offset + _READ_PAGE_CHARS]
    end_pos = aligned_offset + len(excerpt)
    hint = (
        f"\n[CONTINUATION] next_offset={end_pos} (remaining {len(raw_text) - end_pos} chars)."
        if end_pos < len(raw_text)
        else "\n[END OF SOURCE]"
    )
    extra = ", query ignored for offset > 0" if clean_query else ""
    return excerpt, [(aligned_offset, end_pos)], hint, extra


def read_source(
    ctx: RunContext[SectionWriteState],
    source_id: str,
    query: str = "",
    offset: int = 0,
) -> str:
    """Inspect fetched full text of a registered source by ID, focused by query or aligned page offset."""
    state = ctx.deps
    if state.finalized:
        return "Section already finalized. Stop now."
    if gate := _check_read_budget(ctx):
        return gate
    sid = source_id_from_reference(source_id)
    if sid not in state.citation_registry:
        return _with_nav(ctx, f"REJECTED: source_id {sid!r} is not in the allowed source registry.")
    raw_text, kind = state.toolkit.read_source_text(sid)
    raw_text = raw_text.strip()
    if not raw_text:
        return _with_nav(ctx, f"[EMPTY] No text available for [S:{sid}].")
    if kind != "full_text":
        return _with_nav(
            ctx,
            f"REJECTED: [S:{sid}] is snippet_only (no fetched full text on disk); "
            "rely on its evidence card or inspect a full_text source.",
        )
    state.full_text_ids.add(sid)
    aligned_offset = (max(0, int(offset)) // _READ_PAGE_CHARS) * _READ_PAGE_CHARS
    if aligned_offset >= len(raw_text):
        return _with_nav(ctx, f"REJECTED: offset {aligned_offset} is past end of [S:{sid}] ({len(raw_text)} chars).")
    existing = state.read_spans.get(sid, [])
    excerpt, cand_spans, next_hint, extra_note = _slice_full_text(raw_text, query.strip(), aligned_offset, existing)
    overlap = span_overlap_ratio(existing, cand_spans)
    if overlap >= _OVERLAP_REJECT_RATIO:
        nxt = next_unread_offset(existing, len(raw_text), _READ_PAGE_CHARS)
        guidance = f"Advance offset={nxt} for unread regions or draft." if nxt is not None else "Full document already covered."
        return _with_nav(ctx, f"REJECTED: passage of [S:{sid}] already read ({round(overlap * 100)}% overlap). {guidance}")
    state.read_calls += 1
    state.read_spans[sid] = merge_spans(existing, cand_spans)
    projected = project_evidence_sources(excerpt, state.citation_registry)
    meta_note = f"(offset={aligned_offset}, read #{state.read_calls}, kind={kind}{extra_note})"
    return _with_nav(ctx, f"--- [S:{sid}] {meta_note} ---\n{projected}{next_hint}")


def find_uncited_evidence(
    ctx: RunContext[SectionWriteState],
    question: str,
) -> str:
    """Retrieve up to 5 uncited independent EvidenceCards relevant to ``question``."""
    state = ctx.deps
    if state.finalized:
        return "Section already finalized. Stop now."
    if gate := _check_read_budget(ctx):
        return gate
    picked = rank_uncited_cards(state, question, top_k=5)
    if not picked:
        return _with_nav(ctx, "No additional uncited source families matched this question.")
    return _with_nav(
        ctx,
        "[UNCITED INDEPENDENT EVIDENCE]\n"
        + "\n".join(format_card_brief(c, state.citation_registry) for c in picked),
    )


async def _fetch_and_format_gap(
    state: SectionWriteState,
    sources: list[RetrievedSource],
    clean_query: str,
) -> str:
    unfetched = [s for s in sources if not s.has_full_text]
    top = min(unfetched, key=lambda s: 0 if s.alt_fetch_urls else 1) if unfetched else None
    doc = None
    if top is not None:
        try:
            doc = await state.toolkit.fetch(
                top.source_id,
                focus_query=clean_query,
                max_chars=state.toolkit.default_fetch_max_chars,
            )
        except Exception as exc:  # noqa: BLE001 — fail-open preserves CancelledError and snippets
            logger.opt(exception=exc).warning(
                "[write] section={} gap_fetch failed source={} err={}",
                state.section.section_id,
                top.source_id,
                summarize_error(exc),
            )
            doc = None

    lines = ["[GAP SEARCH RESULTS]"]
    for src in sources[:5]:
        snip = " ".join((src.snippet or "").split())[:220]
        lines.append(f"- [S:{src.source_id}] ({src.adapter_id}) {src.title[:80]} :: {snip}")
    if top is not None and doc is not None and doc.status in {"ok", "cached"} and doc.text.strip():
        state.full_text_ids.add(top.source_id)
        excerpt = focus_extract_text(doc.text, clean_query, _GAP_EXCERPT_CHARS)
        lines.append(f"\n[TOP-1 FETCHED EXCERPT S:{top.source_id}]\n{excerpt}")
    elif top is not None:
        lines.append("(Full-text fetch unavailable for top candidate; use snippets above.)")
    lines.append(f"(gap search {state.gap_searches}/{state.max_gap_searches})")
    return project_evidence_sources("\n".join(lines), state.citation_registry)


async def investigate_gap(
    ctx: RunContext[SectionWriteState],
    query: str,
    adapters: list[str] | None = None,
) -> str:
    """Search 1-2 selected adapter IDs for missing concrete metrics, counter-examples, or primary sources."""
    state = ctx.deps
    if state.finalized:
        return "Section already finalized. Stop now."
    if gate := _check_read_budget(ctx):
        return gate
    clean_query = " ".join((query or "").split())
    if not clean_query:
        return _with_nav(ctx, "REJECTED: query must not be empty.")
    if state.gap_searches >= state.max_gap_searches:
        return _with_nav(
            ctx,
            f"REJECTED: gap search budget exhausted ({state.gap_searches}/{state.max_gap_searches}). "
            "Write with existing evidence and call finalize_section.",
        )
    adapter_key = ",".join(sorted({a.strip().casefold() for a in (adapters or ()) if a.strip()})) or "web"
    q_key = f"{adapter_key}:{clean_query.casefold()}"
    if q_key in state.gap_queries:
        return _with_nav(ctx, "REJECTED: duplicate gap search query in this section. Try a distinct query or proceed.")

    state.gap_searches += 1
    state.gap_queries.add(q_key)
    try:
        sources = await state.toolkit.search(clean_query, adapters=adapters, limit=5)
    except Exception as exc:  # noqa: BLE001 — fail-open preserves CancelledError
        logger.opt(exception=exc).warning(
            "[write] section={} gap_search failed adapters={} err={}",
            state.section.section_id,
            adapter_key,
            summarize_error(exc),
        )
        return _with_nav(
            ctx,
            f"Gap search unavailable ({type(exc).__name__}); proceed with existing evidence "
            f"(gap search {state.gap_searches}/{state.max_gap_searches}).",
        )
    if not sources:
        return _with_nav(
            ctx,
            f"No sources found for {clean_query!r} "
            f"(gap search {state.gap_searches}/{state.max_gap_searches}).",
        )
    state.refresh_citation_registry(src.source_id for src in sources)
    return _with_nav(ctx, await _fetch_and_format_gap(state, sources, clean_query))


def write_section_part(
    ctx: RunContext[SectionWriteState],
    heading: str,
    body_markdown: str,
) -> str:
    """Append one validated subsection or opening block to the section draft and persist it."""
    state = ctx.deps
    if state.finalized:
        return "Section already finalized. Stop now."
    clean_heading = heading.strip().lstrip("#").strip()
    allowed_children = [h.strip() for h in state.section.child_headings if h.strip()]
    if clean_heading:
        canonical = next((h for h in allowed_children if titles_equivalent(clean_heading, h)), None)
        if canonical is None:
            return _with_nav(
                ctx,
                f"REJECTED: heading {clean_heading!r} is not in assigned child_headings "
                f"{allowed_children}. Pass an assigned child heading or ''.",
            )
        clean_heading = canonical

    normalized = normalize_draft_citations(body_markdown).strip()
    filtered = filter_output_markdown(
        normalized,
        allowed_source_ids=state.citation_registry.keys(),
        stage=f"write:{state.section.section_id}",
    )
    if filtered.removed:
        reasons = sorted({str(r.get("reason")) for r in filtered.removed})
        return _with_nav(
            ctx,
            f"REJECTED: draft contained {len(filtered.removed)} citation/format violation(s) "
            f"({', '.join(reasons)}). Use ONLY registered [S:<12hex>] markers, zero bare URLs, "
            "and zero internal pipeline IDs, then retry write_section_part.",
        )

    body = strip_colliding_section_headings(
        filtered.markdown,
        title=state.section.title,
        section_level=state.section.level,
        keep_first_heading=False,
    )
    body, _demoted = demote_unassigned_headings(body, allowed_titles=[state.section.title, *allowed_children])
    addition = format_section_part(
        state.draft_buffer,
        body,
        section_title=state.section.title,
        section_level=state.section.level,
        child_heading=clean_heading,
    )
    if not addition:
        return _with_nav(ctx, "REJECTED: empty body_markdown after cleaning; nothing written.")

    state.ensure_header()
    state.draft_buffer = state.draft_buffer.rstrip() + "\n\n" + addition + "\n"
    state.parts_written += 1
    state.persist_buffer()
    state.events.emit(
        "section_part_written",
        stage="write",
        payload={
            "section_id": state.section.section_id,
            "heading": clean_heading or state.section.title,
            "part_index": state.parts_written,
            "chars_total": len(state.draft_buffer),
        },
    )
    return _with_nav(ctx, state.status_feedback("WROTE PART."))


def revise_section_part(
    ctx: RunContext[SectionWriteState],
    old_text: str,
    new_text: str,
) -> str:
    """Replace one exact unique snippet in the current draft (hard cap: ``max_revisions``)."""
    state = ctx.deps
    if state.finalized:
        return "Section already finalized. Stop now."
    if not state.draft_buffer.strip():
        return _with_nav(ctx, "REJECTED: draft is empty. Call write_section_part first.")
    if state.review_shown and state.post_review_revisions >= state.max_revisions:
        return _with_nav(
            ctx,
            f"REJECTED: post-audit revision cap reached ({state.post_review_revisions}/{state.max_revisions}). "
            "Call finalize_section now.",
        )
    occurrences = state.draft_buffer.count(old_text)
    if occurrences != 1:
        return _with_nav(ctx, f"REJECTED: old_text must match exactly once in current draft; found {occurrences}.")

    filtered = filter_output_markdown(
        normalize_draft_citations(new_text), allowed_source_ids=state.citation_registry.keys(), stage=f"revise:{state.section.section_id}",
    )
    if filtered.removed:
        reasons = sorted({str(r.get("reason")) for r in filtered.removed})
        return _with_nav(ctx, f"REJECTED: replacement contained invalid citations/format ({', '.join(reasons)}).")

    sanitized = sanitize_revision_headings(
        filtered.markdown, section_title=state.section.title, section_level=state.section.level,
        child_headings=state.section.child_headings, keep_first_heading=state.draft_buffer.startswith(old_text),
        raw_text=new_text,
    )
    candidate = state.draft_buffer.replace(old_text, sanitized, 1)
    lost_children = [h.strip() for h in state.section.child_headings if h.strip() and h.strip() in state.draft_buffer and h.strip() not in candidate]
    if lost_children:
        return _with_nav(ctx, f"REJECTED: replacement removed assigned child heading(s): {', '.join(lost_children)}.")

    state.draft_buffer = candidate
    state.revisions += 1
    if state.review_shown:
        state.post_review_revisions += 1
        label = f"REVISED PART (post-audit {state.post_review_revisions}/{state.max_revisions})."
    else:
        label = f"REVISED PART (draft #{state.revisions})."
    state.persist_buffer()
    return _with_nav(ctx, state.status_feedback(label))


def finalize_section(ctx: RunContext[SectionWriteState]) -> str:
    """Finalize and persist the section draft (at most ONE bounded self-review prompt)."""
    state = ctx.deps
    if state.finalized:
        return "Section already finalized. Stop now."
    if not state.draft_buffer.strip() or state.parts_written == 0:
        return _with_nav(ctx, "REJECTED: no content written yet. Call write_section_part before finalize_section.")

    # Hard one-shot same-context self-audit (sequential mode fast-passes when structure & primary high cards are complete).
    if not state.review_shown and state.needs_post_draft_audit():
        state.review_shown = True
        return _with_nav(ctx, state.finalize_checklist())

    state.finalized = True
    state.persist_buffer()
    return state.status_feedback("SAVED FINAL SECTION.")


def build_writer_tools(*, allow_gap_search: bool = True) -> tuple[Any, ...]:
    """Return the writer tool tuple, omitting ``investigate_gap`` when disabled."""
    base = (read_source, find_uncited_evidence, write_section_part, revise_section_part, finalize_section)
    return (read_source, find_uncited_evidence, investigate_gap, *base[2:]) if allow_gap_search else base


SECTION_WRITER_TOOLS = build_writer_tools(allow_gap_search=True)

__all__ = [
    "SECTION_WRITER_TOOLS", "SectionWriteState", "build_writer_tools", "finalize_section",
    "find_uncited_evidence", "investigate_gap", "read_source", "revise_section_part", "write_section_part",
]
