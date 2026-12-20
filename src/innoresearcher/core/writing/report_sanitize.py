"""Deterministic hygiene for internal pipeline identifiers in report prose."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_URL_RE = re.compile(r"(https?://[^\s)\]>]+)")
_EV_RE = re.compile(r"\bEV-[0-9a-f]{16}\b")
_FACT_RE = re.compile(r"\bFACT-\d+\b")
_SC_RE = re.compile(r"\bSC-\d+(?:#A\d+)?\b")
_OBJ_RE = re.compile(r"\bOBJ-\d+\b")
_STATE_RE = re.compile(
    r"(?<![\w-])(?:unavailable_after_search|partially_covered|"
    r"mention_only|workflow_state)(?![\w-])",
    re.IGNORECASE,
)
_META_COORD_RE = re.compile(
    r"(?:EV-[0-9a-f]{16}\s*的\s*)?locator\s*['\"`]?result:\d+:chars:\d+-\d+['\"`]?"
    r"|EV-[0-9a-f]{16}\s*的\s*locator"
    r"|result:\d+:chars:\d+-\d+"
)
_META_CLAUSE_RE = re.compile(
    r"(?:搜索检查|检索检查|检查点|检查)?\s*SC-\d+(?:#A\d+)?\s*(?:确认|指出|判定|显示|表明)?"
    r"\s*(?:的\s*)?"
)
_ARTIFACT_ID_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:tbl|fig|metric|note|gr|sec)_\d+(?![A-Za-z0-9_]|\.\w)"
)

_STRIP_PATTERNS: tuple[re.Pattern[str], ...] = (
    _META_COORD_RE,
    _META_CLAUSE_RE,
    _EV_RE,
    _FACT_RE,
    _SC_RE,
    _OBJ_RE,
    _STATE_RE,
    _ARTIFACT_ID_RE,
)


@dataclass(slots=True)
class SanitizeResult:
    markdown: str
    removed: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.removed)


def _collapse_inline_ws(text: str) -> str:
    text = re.sub(r"[^\S\n]{2,}", " ", text)
    text = re.sub(r" +([，。；：！？、,.;:!?])", r"\1", text)
    text = re.sub(r"([，。；：！？、]) +", r"\1", text)
    return text


def has_internal_identifiers(text: str) -> bool:
    """True when ``text`` still carries any internal pipeline identifier."""
    if not text:
        return False
    return any(
        pattern.search(part)
        for part in _URL_RE.split(text)[::2]
        for pattern in _STRIP_PATTERNS
    )


def strip_internal_identifiers(markdown: str) -> SanitizeResult:
    """Remove internal pipeline identifier tokens from report markdown (pure, idempotent)."""
    if not markdown:
        return SanitizeResult(markdown, [])

    removed: list[str] = []

    def _strip(pattern: re.Pattern[str], text: str) -> str:
        def _repl(match: re.Match[str]) -> str:
            token = match.group(0).strip()
            if token and token not in removed:
                removed.append(token)
            return ""

        return pattern.sub(_repl, text)

    parts = _URL_RE.split(markdown)
    for index in range(0, len(parts), 2):
        for pattern in _STRIP_PATTERNS:
            parts[index] = _strip(pattern, parts[index])
    cleaned = "".join(parts)
    cleaned = _collapse_inline_ws(cleaned)
    return SanitizeResult(cleaned, removed)


__all__ = [
    "SanitizeResult",
    "has_internal_identifiers",
    "strip_internal_identifiers",
]
