"""Sequential rolling-manuscript helpers and runner for Stage 4 writing."""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

from innoresearcher.core.models import EvidenceCard
from innoresearcher.core.sources.citation_index import SOURCE_CITE_RE
from innoresearcher.research.context_budget import clip_head_tail
from innoresearcher.research.schemas import EvidenceAllocation, SectionSpec

_HEADING_LINE_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_PRIOR_MANUSCRIPT_HEADER = (
    "[MANUSCRIPT WRITTEN SO FAR (completed earlier sections — the reader has just read these; "
    "continue directly with new material for the current section)]"
)
_COMPACT_LEAD_CHARS = 360


def _family_for_source(source_id: str, citation_reg: dict[str, dict[str, Any]]) -> str:
    return str(citation_reg.get(source_id, {}).get("source_family_id") or f"source:{source_id}")


def collect_cited_families(markdown: str, citation_reg: dict[str, dict[str, Any]]) -> set[str]:
    """Extract all cited ``source_family_id`` values present in *markdown*."""
    return {_family_for_source(sid, citation_reg) for sid in SOURCE_CITE_RE.findall(markdown or "")}


def partition_cards_for_section(
    section: SectionSpec,
    cards: list[EvidenceCard],
    allocation: EvidenceAllocation | None,
) -> tuple[list[EvidenceCard], list[EvidenceCard]]:
    """Split *cards* into section-owned primary cards and cross-section supporting cards."""
    if allocation is None:
        return list(cards), []
    by_id = {card.source_id: card for card in cards}
    primary = [by_id[sid] for sid in dict.fromkeys(allocation.primary_by_section.get(section.section_id, [])) if sid in by_id]
    primary_ids = {card.source_id for card in primary}
    supporting = [
        by_id[sid]
        for sid in dict.fromkeys(allocation.supporting_by_section.get(section.section_id, []))
        if sid in by_id and sid not in primary_ids
    ]
    return primary, supporting


def filter_delta_supporting_cards(
    supporting_cards: list[EvidenceCard],
    *,
    prior_cited_families: frozenset[str] | set[str],
    citation_reg: dict[str, dict[str, Any]],
) -> list[EvidenceCard]:
    """Drop cross-section supporting cards whose source family was already cited earlier."""
    if not prior_cited_families:
        return list(supporting_cards)
    return [
        card
        for card in supporting_cards
        if _family_for_source(card.source_id, citation_reg) not in prior_cited_families
    ]


def _compact_prior_section(body: str) -> str:
    """Fallback compact skeleton (headings, opening paragraph, and table headers) on budget overflow."""
    kept: list[str] = []
    captured_prose = False
    in_table = False
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            in_table = False
            continue
        if _HEADING_LINE_RE.match(stripped):
            kept.append(stripped)
            in_table = False
            continue
        if stripped.startswith("|") and stripped.endswith("|"):
            if not in_table:
                kept.append(f"Table: {stripped}")
                in_table = True
            continue
        in_table = False
        if not captured_prose:
            kept.append(stripped[:_COMPACT_LEAD_CHARS])
            captured_prose = True
    return "\n".join(kept)


def format_prior_manuscript(
    prior_sections: Sequence[tuple[SectionSpec, str]],
    *,
    max_chars: int,
) -> str:
    """Render completed prior sections append-only for Prefix KV-Cache reuse (fail-open on overflow)."""
    entries = [(sec, text.strip()) for sec, text in prior_sections if text and text.strip()]
    if not entries or max_chars <= 0:
        return ""
    full_body = "\n\n".join(text for _, text in entries)
    full_block = f"{_PRIOR_MANUSCRIPT_HEADER}\n{full_body}"
    if len(full_block) <= max_chars:
        return full_block

    older = [_compact_prior_section(text) for _, text in entries[:-1]]
    combined = "\n\n".join([*(part for part in older if part), entries[-1][1]])
    usable = max(256, max_chars - len(_PRIOR_MANUSCRIPT_HEADER) - 1)
    if len(combined) > usable:
        combined = clip_head_tail(combined, usable)
    return f"{_PRIOR_MANUSCRIPT_HEADER}\n{combined}"


async def run_sections_sequential(
    sections: Sequence[SectionSpec],
    *,
    citation_reg_fn: Callable[[], dict[str, dict[str, Any]]],
    prior_char_budget: int,
    write_section_fn: Callable[
        [SectionSpec, str, frozenset[str], dict[str, dict[str, Any]]],
        Awaitable[tuple[str, str]],
    ],
) -> list[tuple[str, str]]:
    """Write sections strictly in order, rolling finalized text and cited families forward."""
    pairs: list[tuple[str, str]] = []
    prior_sections: list[tuple[SectionSpec, str]] = []
    prior_families: set[str] = set()
    for section in sections:
        citation_reg = citation_reg_fn()
        prior_text = format_prior_manuscript(prior_sections, max_chars=prior_char_budget)
        sid, body = await write_section_fn(section, prior_text, frozenset(prior_families), citation_reg)
        pairs.append((sid, body))
        prior_sections.append((section, body))
        prior_families.update(collect_cited_families(body, citation_reg_fn()))
    return pairs


__all__ = [
    "collect_cited_families",
    "filter_delta_supporting_cards",
    "format_prior_manuscript",
    "partition_cards_for_section",
    "run_sections_sequential",
]
