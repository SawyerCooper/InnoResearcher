"""Deterministic structural and citation-grounding diagnostics for generated reports."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from innoresearcher.core.models import ReportMetrics
from innoresearcher.core.sources.citation_index import (
    SOURCE_ID_RE,
    SOURCE_MARKER_RE,
    build_source_registry_index,
)
from innoresearcher.core.writing.assembler import find_bodyless_headings
from innoresearcher.core.writing.citations import (
    CitationResolver,
    count_bibliography_entries,
    normalize_draft_citations,
    strip_embedded_bibliography,
)
from innoresearcher.core.writing.report_sanitize import has_internal_identifiers

_NUM_CITE_RE = re.compile(r"\[(\d{1,3})\]")
_BIB_ENTRY_RE = re.compile(r"^\[(\d{1,3})\]\s+.*?(https?://\S+)\s*$", re.MULTILINE)
_TABLE_SEP_RE = re.compile(r"^[\s|:\-—+]+$")
_WS_RE = re.compile(r"\s+")


def compute_paragraph_repetition_ratio(
    body: str,
    *,
    shingle_size: int = 48,
    stride: int = 16,
) -> float:
    """Measure cross-paragraph text redundancy via character shingle overlap in ``[0.0, 1.0]``."""
    if not body or not body.strip():
        return 0.0

    raw_paragraphs = re.split(r"\n\s*\n", body.strip())
    prose_paragraphs: list[str] = []
    for para in raw_paragraphs:
        lines = [
            line.strip()
            for line in para.splitlines()
            if line.strip()
            and not line.lstrip().startswith("#")
            and not _TABLE_SEP_RE.match(line.strip())
        ]
        if not lines:
            continue
        collapsed = _WS_RE.sub(" ", " ".join(lines)).strip().casefold()
        if len(collapsed) >= shingle_size:
            prose_paragraphs.append(collapsed)

    if len(prose_paragraphs) < 2:
        return 0.0

    seen_shingles: set[str] = set()
    repeated = 0
    checked = 0

    for idx, para in enumerate(prose_paragraphs):
        shingles: list[str] = [
            para[pos : pos + shingle_size]
            for pos in range(0, len(para) - shingle_size + 1, stride)
        ]
        tail = para[-shingle_size:]
        if not shingles or shingles[-1] != tail:
            shingles.append(tail)

        if idx > 0:
            checked += len(shingles)
            repeated += sum(1 for sh in shingles if sh in seen_shingles)
        seen_shingles.update(shingles)

    if checked == 0:
        return 0.0
    return round(min(1.0, max(0.0, repeated / checked)), 4)


def _evaluate_assembled_numbered_citations(
    markdown: str,
    registry: Mapping[str, Mapping[str, Any]],
) -> tuple[str, int, int, list[str], list[str]]:
    """Fallback citation evaluator for already-assembled ``[N]`` + bibliography markdown."""
    index = build_source_registry_index(registry)
    bib_num_to_sid: dict[int, str | None] = {}
    for match in _BIB_ENTRY_RE.finditer(markdown):
        num = int(match.group(1))
        url = match.group(2).rstrip(").,;]}>")
        bib_num_to_sid[num] = index.source_id_for_url(url)

    body = strip_embedded_bibliography(markdown)
    total_markers = 0
    valid_markers = 0
    cited_sids: list[str] = []
    unknown_ids: list[str] = []
    seen_sids: set[str] = set()
    seen_unknown: set[str] = set()

    for match in _NUM_CITE_RE.finditer(body):
        num = int(match.group(1))
        total_markers += 1
        sid = bib_num_to_sid.get(num)
        if sid is not None:
            valid_markers += 1
            if sid not in seen_sids:
                seen_sids.add(sid)
                cited_sids.append(sid)
        else:
            key = f"[{num}]"
            if key not in seen_unknown:
                seen_unknown.add(key)
                unknown_ids.append(key)

    return body, total_markers, valid_markers, cited_sids, unknown_ids


def compute_report_metrics(
    markdown: str,
    registry: Mapping[str, Mapping[str, Any]],
    *,
    report_language: str = "en",
) -> ReportMetrics:
    """Compute pure deterministic structural and citation-grounding diagnostics.

    Accepts either draft markdown using ``[S:<12hex>]`` markers OR an already
    assembled report using sequential ``[N]`` markers with a bibliography block.
    """
    if not markdown or not markdown.strip():
        return ReportMetrics(
            citation_precision_structural=0.0,
            cited_markers_total=0,
            effective_unique_sources=0,
            unique_source_families=0,
            unknown_source_ids_count=0,
            marker_residue_count=0,
            paragraph_repetition_ratio=0.0,
            heading_structure_valid=False,
            no_internal_id_leak=True,
            body_chars=0,
        )

    reg_dict: dict[str, dict[str, Any]] = {k: dict(v) for k, v in registry.items()}
    reg_index = build_source_registry_index(reg_dict)

    has_s_markers = bool(SOURCE_MARKER_RE.search(markdown))
    has_bib = count_bibliography_entries(markdown) > 0

    if has_s_markers or not has_bib:
        normalized_body = strip_embedded_bibliography(normalize_draft_citations(markdown))
        all_tokens = SOURCE_MARKER_RE.findall(normalized_body)
        total_markers = len(all_tokens)
        valid_markers = sum(
            1 for tok in all_tokens if SOURCE_ID_RE.fullmatch(tok) and tok in reg_dict
        )
        resolver = CitationResolver(report_language=report_language)
        resolved = resolver.resolve(markdown, reg_dict)
        body = resolved.body
        cited_sids = resolved.cited_source_ids
        unknown_count = len(resolved.unknown_source_ids)
        residue_count = len(resolved.marker_residue)
    else:
        (
            body,
            total_markers,
            valid_markers,
            cited_sids,
            unknown_list,
        ) = _evaluate_assembled_numbered_citations(markdown, reg_dict)
        unknown_count = len(unknown_list)
        residue_count = len(SOURCE_MARKER_RE.findall(body))

    citation_precision = round(valid_markers / total_markers, 4) if total_markers > 0 else 0.0
    unique_sources = len(cited_sids)
    unique_families = len({reg_index.family_for(sid) for sid in cited_sids})
    repetition_ratio = compute_paragraph_repetition_ratio(body)
    heading_valid = len(find_bodyless_headings(body)) == 0
    no_internal_leak = not has_internal_identifiers(body)
    body_chars = len(body.strip())

    return ReportMetrics(
        citation_precision_structural=citation_precision,
        cited_markers_total=total_markers,
        effective_unique_sources=unique_sources,
        unique_source_families=unique_families,
        unknown_source_ids_count=unknown_count,
        marker_residue_count=residue_count,
        paragraph_repetition_ratio=repetition_ratio,
        heading_structure_valid=heading_valid,
        no_internal_id_leak=no_internal_leak,
        body_chars=body_chars,
    )


__all__ = [
    "compute_paragraph_repetition_ratio",
    "compute_report_metrics",
]
