"""Single source of truth for report heading markers, normalization, and validation."""

from __future__ import annotations

import re
import unicodedata

_MARKDOWN_PREFIX_RE = re.compile(r"^\s*#{1,6}\s*")
_QUOTE_TRANSLATION = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})
_NUMBERING_PREFIX_RE = re.compile(
    r"^\s*(?:(?:\d+(?:\.\d+)*)(?:[.)、:]|\s+)?|[\(（]?[\u4e00-\u9fa5]{1,4}[\)）.、:])\s*"
)
_SPACE_RE = re.compile(r"\s+")
_HEADING_LINE_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_PLANNING_HEADING_TITLES = frozenset(
    {
        "输出格式模板",
        "关键内容要点与证据分配",
        "必须覆盖要点",
        "output format template",
        "key content points & evidence allocation",
        "required mandates",
    }
)


def presentation_title_key(title: str) -> str:
    """Normalize presentation numbering/markdown prefixes while preserving semantics."""
    value = unicodedata.normalize("NFKC", str(title or "")).translate(_QUOTE_TRANSLATION)
    value = _MARKDOWN_PREFIX_RE.sub("", value)
    value = _NUMBERING_PREFIX_RE.sub("", value)
    return _SPACE_RE.sub(" ", value).strip().casefold()


def heading_marker(level: int) -> str:
    """Return the canonical Markdown marker for a skeleton level."""
    return "#" * max(2, min(int(level), 6))


def child_heading_marker(level: int) -> str:
    """Return the marker one level below a skeleton section."""
    return heading_marker(int(level) + 1)


def normalize_title(text: str) -> str:
    """Canonical title comparison form: whitespace-folded and case-folded."""
    return re.sub(r"\s+", " ", text).strip().casefold()


def titles_equivalent(left: str, right: str) -> bool:
    """True when two headings name the same section, ignoring numbering."""
    if not str(left).strip() or not str(right).strip():
        return False
    return presentation_title_key(left) == presentation_title_key(right)


def has_section_heading(markdown: str, title: str) -> bool:
    """Return True when *markdown* already contains a heading equivalent to *title*."""
    if not markdown or not title.strip():
        return False
    for line in markdown.splitlines():
        match = _HEADING_LINE_RE.match(line.strip())
        if match and titles_equivalent(match.group(2), title):
            return True
    return False


def format_section_part(
    draft_buffer: str,
    body: str,
    *,
    section_title: str,
    section_level: int,
    child_heading: str,
) -> str:
    """Attach a canonical child heading once, stripping any matching leading echo in *body*."""
    cleaned = body.strip()
    if child_heading:
        lines = cleaned.splitlines()
        first = _HEADING_LINE_RE.match(lines[0].strip()) if lines else None
        if first and titles_equivalent(first.group(2), child_heading):
            cleaned = "\n".join(lines[1:]).strip()
    if not cleaned:
        return ""
    needs_header = (
        bool(child_heading)
        and not titles_equivalent(child_heading, section_title)
        and not has_section_heading(draft_buffer, child_heading)
    )
    if needs_header:
        return f"{child_heading_marker(section_level)} {child_heading}\n\n{cleaned}"
    return cleaned


def strip_colliding_section_headings(
    markdown: str,
    *,
    title: str,
    section_level: int,
    keep_first_heading: bool = True,
) -> str:
    """Drop duplicate section titles and nest too-shallow headings."""
    if not markdown:
        return markdown
    child_marker = child_heading_marker(section_level)
    child_level = len(child_marker)
    lines = markdown.splitlines()
    first_index = next((i for i, line in enumerate(lines) if line.strip()), None)
    out: list[str] = []
    for index, line in enumerate(lines):
        match = _HEADING_LINE_RE.match(line.strip())
        if match is None:
            out.append(line)
            continue
        marker, heading_text = match.groups()
        heading_text = heading_text.strip()
        depth = len(marker)
        if keep_first_heading and index == first_index:
            out.append(line)
            continue
        heading_norm = normalize_title(heading_text)
        if heading_norm in _PLANNING_HEADING_TITLES:
            out.append(line)
            continue
        if titles_equivalent(heading_text, title):
            continue
        if depth < child_level:
            out.append(f"{child_marker} {heading_text}")
            continue
        out.append(line)
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def demote_unassigned_headings(
    markdown: str, *, allowed_titles: list[str]
) -> tuple[str, list[str]]:
    """Keep only skeleton headings; convert unassigned headings to bold lead-ins."""
    if not markdown:
        return markdown, []
    demoted: list[str] = []
    out: list[str] = []
    for line in markdown.splitlines():
        match = _HEADING_LINE_RE.match(line.strip())
        if match is None:
            out.append(line)
            continue
        heading_text = match.group(2).strip()
        if normalize_title(heading_text) in _PLANNING_HEADING_TITLES or any(
            titles_equivalent(heading_text, title) for title in allowed_titles
        ):
            out.append(line)
            continue
        demoted.append(heading_text)
        out.append(f"**{heading_text.strip('*').strip()}**")
    return "\n".join(out), demoted


def validate_section_heading_structure(
    body: str,
    *,
    title: str,
    section_level: int,
    child_headings: list[str] | None = None,
) -> list[str]:
    """Return hard structural errors for a finalized section draft."""
    errors: list[str] = []
    lines = body.splitlines()
    first_index = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first_index is None:
        return ["draft is empty"]
    if first_index != 0:
        errors.append("draft must begin with its section heading")

    first = _HEADING_LINE_RE.match(lines[first_index].strip())
    expected_marker = heading_marker(section_level)
    if first is None:
        errors.append(f"draft must begin with `{expected_marker} {title}`")
    else:
        marker, actual_title = first.groups()
        if marker != expected_marker or actual_title.strip() != title.strip():
            errors.append(f"first heading must be exactly `{expected_marker} {title}`")

    title_norm = normalize_title(title)
    expected_norms = [
        normalize_title(heading)
        for heading in (child_headings or [])
        if heading.strip()
    ]
    seen_expected: list[str] = []
    child_level = len(child_heading_marker(section_level))

    for index, line in enumerate(lines):
        match = _HEADING_LINE_RE.match(line.strip())
        if match is None:
            continue
        marker, heading_text = match.groups()
        heading_norm = normalize_title(heading_text)
        depth = len(marker)
        if heading_norm in _PLANNING_HEADING_TITLES:
            errors.append(f"planning heading leaked into draft: {heading_text!r}")
        if index != first_index and heading_norm == title_norm:
            errors.append("section heading is repeated inside its own body")
        if index != first_index and depth < child_level:
            errors.append(
                f"heading {heading_text!r} is level {depth}; it must be nested below level {section_level}"
            )
        if heading_norm in expected_norms:
            seen_expected.append(heading_norm)

    if expected_norms and seen_expected != expected_norms:
        errors.append("child headings must appear exactly once and in skeleton order")
    return errors


def sanitize_revision_headings(
    text: str,
    *,
    section_title: str,
    section_level: int,
    child_headings: list[str],
    keep_first_heading: bool = False,
    raw_text: str | None = None,
) -> str:
    """Clean colliding/unassigned headings inside a revision snippet while preserving outer whitespace."""
    ref = text if raw_text is None else raw_text
    lead_len = len(ref) - len(ref.lstrip())
    trail_len = len(ref) - len(ref.rstrip())
    lead_ws = ref[:lead_len]
    trail_ws = ref[len(ref) - trail_len :] if trail_len else ""
    body = text.strip()
    if not body:
        return ""
    if any(_HEADING_LINE_RE.match(line.strip()) for line in body.splitlines()):
        allowed = [section_title, *(h.strip() for h in child_headings if h.strip())]
        body = strip_colliding_section_headings(
            body,
            title=section_title,
            section_level=section_level,
            keep_first_heading=keep_first_heading,
        )
        body, _ = demote_unassigned_headings(body, allowed_titles=allowed)
    return f"{lead_ws}{body}{trail_ws}"


__all__ = [
    "child_heading_marker",
    "demote_unassigned_headings",
    "format_section_part",
    "has_section_heading",
    "heading_marker",
    "normalize_title",
    "presentation_title_key",
    "sanitize_revision_headings",
    "strip_colliding_section_headings",
    "titles_equivalent",
    "validate_section_heading_structure",
]
