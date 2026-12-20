"""Deterministic Stage 5 diff-patch matching and citation-conservation guards."""

from __future__ import annotations

from typing import Any

from innoresearcher.core.sources.citation_index import SOURCE_CITE_RE
from innoresearcher.core.sources.output_filter import filter_output_markdown
from innoresearcher.core.writing.citations import normalize_draft_citations
from innoresearcher.research.schemas import TargetedEdit

_MAX_GLOBAL_EDITS = 12
_QUOTE_TRANSLATION = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})


def _locate_unique_patch_span(body: str, old_text: str) -> tuple[int, int, int, str]:
    """Return ``(start, end, match_count, match_mode)`` using 1:1 quote-normalized fallback."""
    if not old_text:
        return -1, -1, 0, "none"
    exact = body.count(old_text)
    if exact == 1:
        start = body.find(old_text)
        return start, start + len(old_text), 1, "exact"
    if exact > 1:
        return -1, -1, exact, "none"
    norm_body = body.translate(_QUOTE_TRANSLATION)
    norm_old = old_text.translate(_QUOTE_TRANSLATION)
    norm_hits = norm_body.count(norm_old)
    if norm_hits == 1:
        start = norm_body.find(norm_old)
        return start, start + len(norm_old), 1, "quote_normalized"
    return -1, -1, norm_hits, "none"


def apply_safe_targeted_edits(
    body: str,
    edits: list[TargetedEdit],
    *,
    allowed_source_ids: set[str],
) -> tuple[str, list[dict[str, Any]]]:
    """Apply diff patches with deterministic uniqueness, filter, and citation-conservation guards."""
    current = body
    audit: list[dict[str, Any]] = []

    for idx, edit in enumerate(edits[:_MAX_GLOBAL_EDITS]):
        row: dict[str, Any] = {
            "index": idx,
            "section_hint": edit.section_hint,
            "reason": edit.reason,
            "status": "rejected",
            "reject_reason": "",
            "match_mode": "none",
        }
        # Guard 1: unique match (exact first, 1:1 curly/straight quote fallback when 0 exact hits)
        start, end, matches, match_mode = _locate_unique_patch_span(current, edit.old_text)
        row["match_mode"] = match_mode
        if matches != 1 or start < 0:
            row["reject_reason"] = f"non_unique_match({matches})"
            audit.append(row)
            continue

        matched_slice = current[start:end]
        # Guard 2: clean replacement (no invalid citations / bare URLs / internal IDs)
        normalized_new = normalize_draft_citations(edit.new_text)
        filtered = filter_output_markdown(
            normalized_new, allowed_source_ids=allowed_source_ids, stage="editor_patch"
        )
        if filtered.removed:
            row["reject_reason"] = "replacement_failed_output_filter"
            audit.append(row)
            continue

        # Guard 3: citation conservation — never silently drop the sole occurrence of a valid source
        old_cites = set(SOURCE_CITE_RE.findall(matched_slice))
        new_cites = set(SOURCE_CITE_RE.findall(filtered.markdown))
        dropped_cites = old_cites - new_cites
        candidate_body = current[:start] + filtered.markdown + current[end:]
        remaining_cites = set(SOURCE_CITE_RE.findall(candidate_body))
        lost_unique = dropped_cites - remaining_cites
        if lost_unique:
            row["reject_reason"] = f"would_drop_unique_citations({sorted(lost_unique)})"
            audit.append(row)
            continue

        current = candidate_body
        row["status"] = "applied"
        audit.append(row)

    return current, audit


__all__ = ["apply_safe_targeted_edits"]

