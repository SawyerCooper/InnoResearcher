"""Deterministic report assembly, citation resolution, sanitization, and writing rules."""

from __future__ import annotations

from innoresearcher.core.writing.assembler import (
    ReportAssembler,
    assemble_report_body,
    drop_bodyless_headings,
    find_bodyless_headings,
    missing_writable_groups,
)
from innoresearcher.core.writing.citations import (
    CitationResolver,
    CitationResult,
    count_bibliography_entries,
    normalize_draft_citations,
    strip_embedded_bibliography,
)
from innoresearcher.core.writing.heading_levels import (
    child_heading_marker,
    demote_unassigned_headings,
    heading_marker,
    normalize_title,
    presentation_title_key,
    strip_colliding_section_headings,
    titles_equivalent,
    validate_section_heading_structure,
)
from innoresearcher.core.writing.length_budget import (
    FeedbackStage,
    LengthPolicy,
    length_feedback,
    length_instruction,
    length_metrics,
    resolve_length_policy,
)
from innoresearcher.core.writing.report_sanitize import (
    SanitizeResult,
    has_internal_identifiers,
    strip_internal_identifiers,
)
from innoresearcher.core.writing.writing_rules import (
    draft_review,
    editorial_block,
    reasoning_rule,
    writing_rules,
)

__all__ = [
    "CitationResolver",
    "CitationResult",
    "FeedbackStage",
    "LengthPolicy",
    "ReportAssembler",
    "SanitizeResult",
    "assemble_report_body",
    "child_heading_marker",
    "count_bibliography_entries",
    "demote_unassigned_headings",
    "draft_review",
    "drop_bodyless_headings",
    "editorial_block",
    "find_bodyless_headings",
    "has_internal_identifiers",
    "heading_marker",
    "length_feedback",
    "length_instruction",
    "length_metrics",
    "missing_writable_groups",
    "normalize_draft_citations",
    "normalize_title",
    "presentation_title_key",
    "reasoning_rule",
    "resolve_length_policy",
    "strip_colliding_section_headings",
    "strip_embedded_bibliography",
    "strip_internal_identifiers",
    "titles_equivalent",
    "validate_section_heading_structure",
    "writing_rules",
]
