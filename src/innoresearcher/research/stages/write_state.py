"""Per-section mutable state and card rendering helpers for Stage 4 ReAct writing."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from pydantic_ai import RunContext
from pydantic_ai.messages import ModelRequest, ToolReturnPart
from rank_bm25 import BM25Okapi

from innoresearcher.config import RoleProfile
from innoresearcher.core.events import EventBus
from innoresearcher.core.models import EvidenceCard
from innoresearcher.core.sources.citation_index import SOURCE_CITE_RE, source_id_from_reference
from innoresearcher.core.text_io import atomic_write_text
from innoresearcher.core.writing.heading_levels import heading_marker
from innoresearcher.core.writing.length_budget import length_feedback
from innoresearcher.plugins.retrieval.fetcher import tokenize_bilingual
from innoresearcher.plugins.retrieval.toolkit import ResearchToolkit
from innoresearcher.research.context_budget import (
    card_priority_key,
    chars_per_token,
    format_card_brief,
    format_compact_card,
    format_full_card,
    render_partitioned_cards,
)
from innoresearcher.research.schemas import SectionSpec, SynthesisBlueprint

_READ_HEADER_RE = re.compile(r"^--- \[S:([0-9a-f]{12})\]")
_COLLAPSE_MIN_CHARS = 240
_HIGH_WATERMARK = 0.85
_LOW_WATERMARK = 0.50


def merge_spans(existing: list[tuple[int, int]], added: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Return sorted disjoint half-open character spans combining ``existing`` and ``added``."""
    pts = sorted((s, e) for s, e in (*existing, *added) if e > s)
    merged: list[tuple[int, int]] = []
    for start, end in pts:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def span_overlap_ratio(existing: list[tuple[int, int]], candidate: list[tuple[int, int]]) -> float:
    """Return fraction of merged ``candidate`` characters already covered by ``existing`` spans."""
    cand = merge_spans([], candidate)
    total = sum(e - s for s, e in cand)
    if total <= 0 or not existing:
        return 0.0
    covered = sum(max(0, min(ce, ee) - max(cs, es)) for cs, ce in cand for es, ee in existing)
    return covered / total


def next_unread_offset(
    existing: list[tuple[int, int]], total_len: int, page_size: int, *, overlap_cutoff: float = 0.80
) -> int | None:
    """Return the earliest page-aligned offset whose chunk is below ``overlap_cutoff`` covered."""
    for pos in range(0, total_len, page_size):
        if span_overlap_ratio(existing, [(pos, min(total_len, pos + page_size))]) < overlap_cutoff:
            return pos
    return None


@dataclass(slots=True)
class SectionWriteState:
    """Isolated per-section mutable state injected via PydanticAI ``RunContext``."""

    section: SectionSpec
    blueprint: SynthesisBlueprint
    report_language: str
    citation_registry: dict[str, dict[str, Any]]
    toolkit: ResearchToolkit
    all_cards: list[EvidenceCard]
    draft_path: Path
    events: EventBus
    assigned_rubric_lines: list[str] = field(default_factory=list)
    max_revisions: int = 2
    max_gap_searches: int = 2
    max_steps: int = 32
    assigned_source_ids: tuple[str, ...] = ()
    full_text_ids: set[str] = field(default_factory=set)
    prior_cited_families: frozenset[str] = field(default_factory=frozenset)
    sequential_mode: bool = False
    has_prior_manuscript: bool = False
    draft_buffer: str = ""
    read_calls: int = 0
    read_spans: dict[str, list[tuple[int, int]]] = field(default_factory=dict)
    compacted_tool_call_ids: set[str] = field(default_factory=set)
    revisions: int = 0
    post_review_revisions: int = 0
    parts_written: int = 0
    gap_searches: int = 0
    gap_queries: set[str] = field(default_factory=set)
    added_source_ids: list[str] = field(default_factory=list)
    review_shown: bool = False
    finalized: bool = False

    def ensure_header(self) -> None:
        if self.draft_buffer.strip():
            return
        marker = heading_marker(self.section.level)
        self.draft_buffer = f"{marker} {self.section.title.strip()}\n\n"
        self.persist_buffer()

    def persist_buffer(self) -> None:
        atomic_write_text(self.draft_path, self.draft_buffer.rstrip() + "\n")

    def cited_source_ids(self) -> set[str]:
        return set(SOURCE_CITE_RE.findall(self.draft_buffer))

    def cited_families(self) -> set[str]:
        return {
            str(self.citation_registry.get(sid, {}).get("source_family_id") or f"source:{sid}")
            for sid in self.cited_source_ids()
        }

    def missing_child_headings(self) -> list[str]:
        return [h for h in self.section.child_headings if h.strip() and h.strip() not in self.draft_buffer]

    def needs_post_draft_audit(self) -> bool:
        """Sequential mode fast-passes when all child headings and primary high cards are covered."""
        if not self.sequential_mode:
            return True
        return bool(self.missing_child_headings() or self.uncited_primary_high_cards())

    def write_reserve(self) -> int:
        """Exact lower-bound request count required to draft missing parts, finalize, and stop."""
        if self.finalized:
            return 0
        has_children = any(h.strip() for h in self.section.child_headings)
        pending_writes = len(self.missing_child_headings()) if has_children else (0 if self.parts_written > 0 else 1)
        fast_pass = self.sequential_mode and not self.needs_post_draft_audit()
        pending_finalize = 1 if (self.review_shown or fast_pass) else 2
        return pending_writes + pending_finalize + 1

    def uncited_primary_high_cards(self) -> list[EvidenceCard]:
        """Return uncited high-relevance primary cards owned by this section (deduped by family)."""
        assigned = set(self.assigned_source_ids)
        if not assigned:
            return []
        seen_fams = set(self.cited_families()) | set(self.prior_cited_families)
        candidates = sorted(
            (c for c in self.all_cards if c.source_id in assigned and c.relevance == "high"),
            key=card_priority_key,
        )
        picked: list[EvidenceCard] = []
        for card in candidates:
            fam = str(
                self.citation_registry.get(card.source_id, {}).get("source_family_id")
                or f"source:{card.source_id}"
            )
            if fam in seen_fams:
                continue
            seen_fams.add(fam)
            picked.append(card)
        return picked

    def render_nav_footer(self, requests_used: int) -> str:
        """Render a compact append-only progress tail so prior KV-cache prefixes stay byte-identical."""
        remaining = max(0, self.max_steps - requests_used)
        unread_ft = sum(1 for sid in self.assigned_source_ids if sid in self.full_text_ids and sid not in self.read_spans)
        head = (
            f"[NAV] Step {requests_used}/{self.max_steps} (left {remaining}, reserve {self.write_reserve()}) "
            f"| Draft: {len(self.draft_buffer)} chars | Cited families: {len(self.cited_families())} "
            f"| Unread full-text: {unread_ft}"
        )
        headings = [h.strip() for h in self.section.child_headings if h.strip()]
        if not headings:
            return head
        missing = set(self.missing_child_headings())
        marks = " | ".join(f"{'○' if h in missing else '✓'} {h}" for h in headings)
        return f"{head}\n[SUBSECTIONS] {marks}"

    def refresh_citation_registry(self, source_ids: Iterable[str]) -> list[str]:
        """Sync newly registered sources from ``toolkit.registry_store`` into section scope."""
        fresh = self.toolkit.registry_store.to_citation_registry()
        newly_added: list[str] = []
        for raw_sid in source_ids:
            sid = source_id_from_reference(raw_sid)
            if (
                sid
                and sid in fresh
                and sid not in self.citation_registry
                and sid not in self.added_source_ids
            ):
                self.added_source_ids.append(sid)
                newly_added.append(sid)
        self.citation_registry.update(fresh)
        return newly_added

    def status_feedback(self, prefix: str, *, review: bool = False) -> str:
        cited_ids = self.cited_source_ids()
        families = self.cited_families()
        missing = self.missing_child_headings()
        stage = "final" if self.finalized else "review" if review else "edit"
        len_note = length_feedback(self.draft_buffer, self.section.char_budget, policy=self.blueprint.length_policy, stage=stage)
        lines = [
            f"{prefix} Draft: {len(self.draft_buffer)} chars, "
            f"{len(families)} source families ({len(cited_ids)} sources), {self.parts_written} part(s)."
        ]
        if len_note:
            lines.append(len_note)
        if self.finalized:
            lines.append("Section finalized and saved. Stop now.")
        elif missing:
            lines.append("Remaining child headings: " + "; ".join(missing))
        else:
            lines.append("All assigned child headings are covered.")
        return "\n".join(lines)

    def _uncited_audit_blocks(self, audit_query: str) -> list[str]:
        blocks: list[str] = []
        pri_high = self.uncited_primary_high_cards()
        shown_ids: set[str] = set()
        if pri_high:
            top_pri = pri_high[: (5 if self.sequential_mode else 8)]
            shown_ids.update(c.source_id for c in top_pri)
            blocks.append(
                f"Uncited primary high-relevance sources owned by this section ({len(pri_high)} left; "
                "if any add a missing entity, concrete figure, or counter-example, fold them concisely "
                "into existing sentences/tables via revise_section_part without appending sprawling new paragraphs):\n"
                + "\n".join(format_card_brief(c, self.citation_registry) for c in top_pri)
            )
        if self.sequential_mode:
            return blocks
        extra_cap = 4 if pri_high else 6
        extra = [c for c in rank_uncited_cards(self, audit_query, top_k=10) if c.source_id not in shown_ids][:extra_cap]
        if extra:
            blocks.append(
                "Additional uncited independent sources (incorporate concrete metrics, cases, or trade-offs if helpful):\n"
                + "\n".join(format_card_brief(c, self.citation_registry) for c in extra)
            )
        return blocks

    def finalize_checklist(self) -> str:
        """Build the one-shot same-context self-audit checklist."""
        feedback = [self.status_feedback("[ONE-SHOT SAME-CONTEXT SELF-AUDIT]", review=True)]
        missing = self.missing_child_headings()
        if missing:
            feedback.append(f"1. Missing child headings to cover: {', '.join(missing)}.")
        if self.assigned_rubric_lines:
            feedback.append("2. Verify every assigned deliverable rubric item is concretely met:\n" + "\n".join(self.assigned_rubric_lines))
        if self.section.established_points:
            ep_head = (
                "3. Verify delta established points are grounded (any point, case, or figure already grounded "
                "in [MANUSCRIPT WRITTEN SO FAR] is complete — skip it here):"
                if self.sequential_mode and (self.has_prior_manuscript or self.prior_cited_families)
                else "3. Verify every established point (InfoRecall) is grounded with citations:"
            )
            feedback.append(ep_head + "\n" + "\n".join(f"   - {pt}" for pt in self.section.established_points))
        if self.section.analytical_questions:
            feedback.append("4. Verify every analytical question is resolved from evidence:\n" + "\n".join(f"   - {q}" for q in self.section.analytical_questions))
        feedback.append(
            "5. Using the verbatim anchors and primary text you already read in this context, "
            "double-check key table figures, units, entity attributions, and counter_evidence "
            "(fix ONLY concrete mismatches via revise_section_part; do not dilute correct facts)."
        )
        if self.gap_searches < self.max_gap_searches:
            feedback.append(
                f"6. Gap check ({self.gap_searches}/{self.max_gap_searches} used): if a concrete "
                "metric or scope is missing and not in the shared pool, call `investigate_gap` "
                "once followed by `revise_section_part`."
            )
        audit_query = " ".join([self.section.title, self.section.reader_question, *self.section.child_headings])
        feedback.extend(self._uncited_audit_blocks(audit_query))
        if self.sequential_mode and self.max_revisions > 0:
            feedback.append(f"Combine any needed edits into at most {self.max_revisions} `revise_section_part` call(s), then call finalize_section again to save and stop.")
        else:
            feedback.append("Once verified, call finalize_section again to save and stop.")
        return "\n\n".join(feedback)


def rank_uncited_cards(
    state: SectionWriteState, question: str, *, top_k: int = 5
) -> list[EvidenceCard]:
    """Rank uncited independent-family cards against *question* via bilingual BM25."""
    excluded_fams = state.cited_families() | set(state.prior_cited_families)
    candidates = [
        card
        for card in state.all_cards
        if str(
            state.citation_registry.get(card.source_id, {}).get("source_family_id")
            or f"source:{card.source_id}"
        )
        not in excluded_fams
    ]
    if not candidates:
        return []
    preferred = [card for card in candidates if card.relevance != "low"]
    candidates = preferred or candidates
    q_tokens = tokenize_bilingual(question)
    docs = [
        tokenize_bilingual(
            " ".join([*c.dimension_tags, *c.key_facts, *c.quantitative_metrics, *c.counter_evidence])
        )
        or ["_empty_"]
        for c in candidates
    ]
    assigned = set(state.assigned_source_ids)
    scores = BM25Okapi(docs).get_scores(q_tokens) if q_tokens else [0.0] * len(candidates)
    order = sorted(
        range(len(candidates)),
        key=lambda i: (
            float(scores[i])
            + (1.5 if candidates[i].source_id in assigned else 0.0)
            + (0.8 if candidates[i].relevance == "high" else 0.0)
            + (0.5 if candidates[i].quantitative_metrics else 0.0)
        ),
        reverse=True,
    )
    return [candidates[i] for i in order[:top_k]]


def _message_chars(msg: Any) -> int:
    total = 0
    for part in getattr(msg, "parts", ()):
        content = getattr(part, "content", None)
        if content is not None:
            total += len(str(content))
        args = getattr(part, "args", None)
        if args is not None:
            total += len(str(args))
    return total


def _archive_read_returns(
    messages: list[Any], total: int, locked_ids: set[str], *, target_chars: int | None
) -> tuple[list[Any], int, bool]:
    updated = list(messages)
    any_changed = False
    for idx in range(len(updated) - 1):
        if target_chars is not None and total <= target_chars:
            break
        msg = updated[idx]
        if not isinstance(msg, ModelRequest):
            continue
        new_parts = list(msg.parts)
        changed = False
        for p_idx, part in enumerate(new_parts):
            if target_chars is not None and total <= target_chars:
                break
            if not isinstance(part, ToolReturnPart) or part.tool_name != "read_source":
                continue
            call_id = str(getattr(part, "tool_call_id", "") or "")
            if target_chars is None and (not call_id or call_id not in locked_ids):
                continue
            text = str(part.content or "")
            if len(text) <= _COLLAPSE_MIN_CHARS:
                continue
            match = _READ_HEADER_RE.match(text)
            label = f"[S:{match.group(1)}]" if match else "source"
            stub = f"{label} (archived from active window; rely on evidence cards and drafted notes)"
            new_parts[p_idx] = replace(part, content=stub)
            total -= len(text) - len(stub)
            changed = any_changed = True
            if call_id:
                locked_ids.add(call_id)
        if changed:
            updated[idx] = replace(msg, parts=new_parts)
    return (updated if any_changed else messages), total, any_changed


def build_read_source_compactor(profile: RoleProfile, lang: str) -> Any:
    """Batch-archive oldest ``read_source`` returns with 85%->50% hysteresis to protect KV-cache prefixes."""
    avail_tokens = max(1024, profile.max_context_tokens - profile.max_output_tokens)
    scale = chars_per_token(lang)
    high_chars = int(avail_tokens * _HIGH_WATERMARK * scale)
    low_chars = int(avail_tokens * _LOW_WATERMARK * scale)

    def _compact(ctx: RunContext[SectionWriteState], messages: list[Any]) -> list[Any]:
        if len(messages) <= 2:
            return messages
        locked = ctx.deps.compacted_tool_call_ids if ctx.deps is not None else set()
        total = sum(_message_chars(m) for m in messages)
        current, total, _ = _archive_read_returns(messages, total, locked, target_chars=None)
        if total <= high_chars:
            return current
        compacted, _, _ = _archive_read_returns(current, total, locked, target_chars=low_chars)
        return compacted

    return _compact


__all__ = [
    "SectionWriteState", "build_read_source_compactor", "format_card_brief", "format_compact_card",
    "format_full_card", "merge_spans", "next_unread_offset", "rank_uncited_cards",
    "render_partitioned_cards", "span_overlap_ratio",
]
