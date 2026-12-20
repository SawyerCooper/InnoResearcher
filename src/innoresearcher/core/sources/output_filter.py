"""Linear whitelist filtering for section drafts and final report assembly."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from innoresearcher.core.sources.citation_index import SOURCE_ID_RE, SOURCE_MARKER_RE
from innoresearcher.core.writing.report_sanitize import has_internal_identifiers

_BARE_RE = re.compile(r"https?://[^\s)\]>]+")
_MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_SENTENCE_RE = re.compile(r".*?(?:[。！？!?](?=\s|$)|\.(?=\s|$)|$)", re.DOTALL)


@dataclass(slots=True)
class OutputFilterResult:
    markdown: str
    removed: list[dict[str, Any]] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.removed)


def _invalid_sources(text: str, allowed_source_ids: set[str]) -> list[tuple[str, str]]:
    invalid: list[tuple[str, str]] = []
    for source_id in SOURCE_MARKER_RE.findall(text):
        if SOURCE_ID_RE.fullmatch(source_id) is None:
            invalid.append((source_id, "malformed_source_id"))
        elif source_id not in allowed_source_ids:
            invalid.append((source_id, "outside_allowed_registry"))
    prose = _MD_IMAGE_RE.sub(lambda match: f"![{match.group(1)}]()", text)
    for url in _BARE_RE.findall(prose):
        invalid.append((url.rstrip(".,;:!?，。；：！？"), "bare_url_not_allowed"))
    return invalid


def _forbidden_mentions(text: str, literals: tuple[str, ...]) -> list[str]:
    if not literals:
        return []
    folded = text.casefold()
    return [literal for literal in literals if literal in folded]


def _internal_identifier_mentions(text: str) -> list[str]:
    return ["internal_identifier"] if has_internal_identifiers(text) else []


def filter_output_markdown(
    markdown: str,
    *,
    allowed_source_ids: Iterable[str],
    forbidden_literals: Iterable[str] = (),
    stage: str = "write",
) -> OutputFilterResult:
    """Drop the smallest claim unit carrying an invalid citation, bare URL,
    optional excluded literal, or leaked internal identifier."""
    allowed_ids = set(allowed_source_ids)
    normalized_literals = tuple(
        lit.strip().casefold() for lit in forbidden_literals if str(lit).strip()
    )
    output: list[str] = []
    removed: list[dict[str, Any]] = []

    for line in (markdown or "").splitlines():
        invalid = _invalid_sources(line, allowed_ids)
        forbidden = _forbidden_mentions(line, normalized_literals)
        internal = _internal_identifier_mentions(line)
        flagged = bool(invalid or forbidden or internal)
        stripped = line.lstrip()
        if flagged and (
            stripped.startswith(("- ", "* ", "+ ")) or stripped.startswith("|")
        ):
            unit_type = "table_row" if stripped.startswith("|") else "list_item"
            for source, reason in invalid:
                removed.append(_audit_row(source, reason, stage, unit_type))
            for literal in forbidden:
                removed.append(_identity_audit_row(literal, stage, unit_type))
            for reason in internal:
                removed.append(_internal_audit_row(line, reason, stage, unit_type))
            continue
        if flagged:
            kept_sentences: list[str] = []
            for match in _SENTENCE_RE.finditer(line):
                sentence = match.group(0)
                if not sentence:
                    continue
                s_invalid = _invalid_sources(sentence, allowed_ids)
                s_forbidden = _forbidden_mentions(sentence, normalized_literals)
                s_internal = _internal_identifier_mentions(sentence)
                if s_invalid or s_forbidden or s_internal:
                    for source, reason in s_invalid:
                        removed.append(_audit_row(source, reason, stage, "sentence"))
                    for literal in s_forbidden:
                        removed.append(_identity_audit_row(literal, stage, "sentence"))
                    for reason in s_internal:
                        removed.append(_internal_audit_row(sentence, reason, stage, "sentence"))
                else:
                    kept_sentences.append(sentence)
            line = "".join(kept_sentences).strip()
        output.append(line)

    cleaned = "\n".join(output)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return OutputFilterResult(cleaned, removed)


def _audit_row(source: str, reason: str, stage: str, unit_type: str) -> dict[str, str]:
    return {
        "source_hash": hashlib.sha256(source.encode()).hexdigest()[:16],
        "reason": reason,
        "stage": stage,
        "removed_unit": unit_type,
    }


def _identity_audit_row(literal: str, stage: str, unit_type: str) -> dict[str, str]:
    return {
        "source_identity_hash": hashlib.sha256(literal.encode()).hexdigest()[:16],
        "reason": "excluded_literal_mentioned",
        "stage": stage,
        "removed_unit": unit_type,
    }


def _internal_audit_row(text: str, reason: str, stage: str, unit_type: str) -> dict[str, str]:
    return {
        "text_hash": hashlib.sha256(text.encode()).hexdigest()[:16],
        "reason": reason,
        "stage": stage,
        "removed_unit": unit_type,
    }


__all__ = [
    "OutputFilterResult",
    "filter_output_markdown",
]
