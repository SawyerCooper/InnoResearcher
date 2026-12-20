"""Deterministic 2D Live Coverage Matrix and dimension-balanced fetch candidate selection."""

from __future__ import annotations

import re
from collections.abc import Callable

from innoresearcher.core.models import EvidenceCard
from innoresearcher.plugins.retrieval.fetcher import tokenize_bilingual
from innoresearcher.plugins.retrieval.toolkit import RetrievedSource
from innoresearcher.research.schemas import CoverageCell, CoverageMatrix, ResearchPlan

_PAREN_RE = re.compile(r"[（(]([^()（）]+)[)）]")


def _entity_aliases(key: str) -> list[str]:
    """Split bilingual parenthetical / slash aliases while dropping verbose descriptive glosses."""
    raw = " ".join((key or "").split())
    if not raw:
        return []
    head = " ".join(_PAREN_RE.sub(" ", raw).split())
    candidates: list[str] = []
    for part in re.split(r"\s*/\s*", head):
        cleaned = part.strip(" -–—,:;")
        if cleaned:
            candidates.append(cleaned)
    for inner in _PAREN_RE.findall(raw):
        cleaned = inner.strip(" -–—,:;")
        if not cleaned:
            continue
        is_verbose_gloss = bool(candidates) and len(cleaned.split()) > 3
        if not is_verbose_gloss:
            for part in re.split(r"\s*/\s*", cleaned):
                item = part.strip(" -–—,:;")
                if item:
                    candidates.append(item)
    return list(dict.fromkeys(candidates)) or [raw]


def _single_overlap(term: str, blob_norm: str, blob_tokens: set[str], *, strict_entity: bool) -> bool:
    term_norm = " ".join(term.casefold().split())
    if not term_norm:
        return False
    if term_norm in blob_norm:
        return True
    key_tokens = [t for t in tokenize_bilingual(term_norm) if len(t) >= 2]
    if not key_tokens:
        return False
    hits = sum(1 for tok in key_tokens if tok in blob_tokens)
    if strict_entity:
        return hits >= len(key_tokens) if len(key_tokens) <= 3 else hits >= max(2, len(key_tokens) - 1)
    threshold = 1 if len(key_tokens) <= 2 else max(2, len(key_tokens) // 3)
    return hits >= threshold


def _token_overlap(key: str, text_blob: str, *, strict_entity: bool = False) -> bool:
    blob_norm = (text_blob or "").casefold()
    if not (key or "").strip() or not blob_norm:
        return False
    blob_tokens = set(tokenize_bilingual(blob_norm))
    terms = _entity_aliases(key) if strict_entity else [key]
    return any(_single_overlap(t, blob_norm, blob_tokens, strict_entity=strict_entity) for t in terms)


def _card_blob(card: EvidenceCard) -> str:
    return " ".join(
        [
            *card.dimension_tags,
            *card.key_facts,
            *card.quantitative_metrics,
            *card.verbatim_anchors,
        ]
    )


def _score_cell(key: str, kind: str, cards: list[EvidenceCard]) -> CoverageCell:
    is_entity = kind == "entity"
    matched = [c for c in cards if _token_overlap(key, _card_blob(c), strict_entity=is_entity)]
    full_count = sum(1 for c in matched if c.evidence_kind == "full_text")
    metric_count = sum(len(c.quantitative_metrics) for c in matched)
    counter_count = sum(len(c.counter_evidence) for c in matched)
    total = len(matched)
    if total == 0:
        status = "empty"
    elif total >= 2 and (full_count >= 2 or (is_entity and full_count >= 1) or metric_count >= 4):
        status = "covered"
    else:
        status = "thin"
    return CoverageCell(
        key=key,
        kind="entity" if kind == "entity" else "dimension",
        total_sources=total,
        full_text_count=full_count,
        metric_count=metric_count,
        counter_count=counter_count,
        status=status,
    )


def build_coverage_matrix(
    plan: ResearchPlan,
    cards_by_id: dict[str, EvidenceCard],
    *,
    round_idx: int,
) -> CoverageMatrix:
    """Aggregate extracted ``EvidenceCard`` records into a transparent 2D coverage matrix."""
    all_cards = list(cards_by_id.values())
    cards = [c for c in all_cards if c.relevance != "low"] or all_cards
    cells: list[CoverageCell] = [
        _score_cell(dim, "dimension", cards) for dim in plan.dimensions
    ]
    seen_keys = {c.key.casefold() for c in cells}
    entity_cap = 10 if plan.rubric.selection_needed else 6
    for entity in plan.discovered_entities[:entity_cap]:
        if entity.strip() and entity.casefold() not in seen_keys:
            seen_keys.add(entity.casefold())
            cells.append(_score_cell(entity.strip(), "entity", cards))

    full_total = sum(1 for c in cards if c.evidence_kind == "full_text")
    full_ratio = round(full_total / len(cards), 3) if cards else 0.0
    empty_keys = [c.key for c in cells if c.status == "empty"]
    return CoverageMatrix(
        round_idx=round_idx,
        cells=cells,
        full_text_ratio=full_ratio,
        empty_keys=empty_keys,
    )


def format_coverage_matrix(matrix: CoverageMatrix) -> str:
    """Format ``CoverageMatrix`` as a concise table for Lead GapCheck inspection."""
    lines = [
        f"Round {matrix.round_idx} | Full-text ratio: {matrix.full_text_ratio:.0%} | Empty cells: {len(matrix.empty_keys)}",
        "| Kind | Target | Status | Sources | FullText | Metrics | Counter |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for cell in matrix.cells:
        lines.append(
            f"| {cell.kind} | {cell.key[:52]} | {cell.status} | "
            f"{cell.total_sources} | {cell.full_text_count} | {cell.metric_count} | {cell.counter_count} |"
        )
    return "\n".join(lines)


def _source_fetch_priority(src: RetrievedSource) -> tuple[int, float]:
    """Boost sources with open-access PDF/arXiv/PMC direct links so academic full-text rises."""
    has_oa = 1 if src.alt_fetch_urls else 0
    return (has_oa, src.score)


def _round_robin_pick(
    buckets: list[list[RetrievedSource]],
    try_add: Callable[[RetrievedSource], bool],
    limit: int,
    chosen: list[RetrievedSource],
) -> None:
    made_progress = True
    while len(chosen) < limit and made_progress:
        made_progress = False
        for bucket in buckets:
            while bucket:
                if try_add(bucket.pop(0)):
                    made_progress = True
                    break
            if len(chosen) >= limit:
                return


def select_balanced_fetch_candidates(
    sources: list[RetrievedSource],
    *,
    plan: ResearchPlan,
    already_fetched: set[str],
    top_k: int,
    requested_ids: list[str] | None = None,
) -> list[RetrievedSource]:
    """Select diverse full-text fetch targets balanced across dimensions and open-access PDFs."""
    if top_k <= 0:
        return []
    by_id = {s.source_id: s for s in sources}
    chosen: list[RetrievedSource] = []
    seen_ids: set[str] = set()
    seen_families: set[str] = set()

    def _try_add(src: RetrievedSource) -> bool:
        if src.source_id in already_fetched or src.source_id in seen_ids:
            return False
        fam = src.source_family_id or src.source_id
        if fam in seen_families:
            return False
        chosen.append(src)
        seen_ids.add(src.source_id)
        seen_families.add(fam)
        return True

    for sid in requested_ids or []:
        src = by_id.get(sid)
        if src and _try_add(src) and len(chosen) >= top_k:
            return chosen

    pool = sorted(
        (s for s in sources if s.source_id not in already_fetched and s.source_id not in seen_ids),
        key=_source_fetch_priority,
        reverse=True,
    )
    buckets = [
        [s for s in pool if _token_overlap(dim, f"{s.title} {s.snippet}")]
        for dim in plan.dimensions
    ]
    _round_robin_pick(buckets, _try_add, top_k, chosen)
    for src in pool:
        if len(chosen) >= top_k:
            break
        _try_add(src)
    return chosen


__all__ = [
    "build_coverage_matrix",
    "format_coverage_matrix",
    "select_balanced_fetch_candidates",
]
