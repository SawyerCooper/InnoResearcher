"""Citation resolution for report assembly (`[S:12hex]` -> `[N]` + bibliography)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from innoresearcher.core.sources.citation_index import SOURCE_CITE_RE, SOURCE_MARKER_RE

_ORPHAN_NUM_RE = re.compile(r"\[\d{1,3}\]")
_GROUPED_MARKER_RE = re.compile(
    r"\[(?:S:\s*)?[0-9A-Fa-f]{12}(?:(?:\s*[,;，；、]\s*|\s+)(?:S:\s*)?[0-9A-Fa-f]{12})+\s*\](?!\()"
)
_BARE_HEX_MARKER_RE = re.compile(r"\[\s*([0-9A-Fa-f]{12})\s*\](?!\()")
_ADJACENT_SEP_CITES_RE = re.compile(
    r"(\[S:[0-9a-f]{12}\])\s*[,;，；、]\s*(?=\[S:[0-9a-f]{12}\])"
)
_SOURCE_ID_TOKEN_RE = re.compile(r"[0-9A-Fa-f]{12}")
_MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")

_BIBLIOGRAPHY_HEADERS: dict[str, str] = {
    "zh": "## 参考文献",
    "en": "## References",
    "ja": "## 参考文献",
    "ko": "## 참고 문헌",
    "fr": "## Références",
    "de": "## Quellenverzeichnis",
    "es": "## Bibliografía",
    "pt": "## Referências",
    "ru": "## Список литературы",
    "ar": "## المراجع",
}

_EMBEDDED_BIB_RE = re.compile(
    r"(?m)^##\s+(?:"
    + "|".join(
        re.escape(title.removeprefix("## "))
        for title in dict.fromkeys(_BIBLIOGRAPHY_HEADERS.values())
    )
    + r")\s*\n[\s\S]*?(?=^##\s+|\Z)"
)


def normalize_draft_citations(markdown: str) -> str:
    """Normalize the single active ``[S:12hex]`` citation shape, one marker per source."""
    if not markdown:
        return markdown
    md = _GROUPED_MARKER_RE.sub(
        lambda m: "".join(f"[S:{sid.lower()}]" for sid in _SOURCE_ID_TOKEN_RE.findall(m.group(0))),
        markdown,
    )
    md = re.sub(r"\[S:\s*([0-9A-Fa-f]{12})\s*\]", lambda m: f"[S:{m.group(1).lower()}]", md)
    md = _BARE_HEX_MARKER_RE.sub(lambda m: f"[S:{m.group(1).lower()}]", md)
    md = re.sub(r"\[\[S:([0-9a-f]{12})\]\]", r"[S:\1]", md)
    md = _ORPHAN_NUM_RE.sub("", md)
    md = _ADJACENT_SEP_CITES_RE.sub(r"\1", md)
    return md


def count_bibliography_entries(markdown: str) -> int:
    """Count final numbered references without treating body markers as sources."""
    return sum(
        len(re.findall(r"^\[\d+\]", block.group(0), re.MULTILINE))
        for block in _EMBEDDED_BIB_RE.finditer(markdown)
    )


def strip_embedded_bibliography(markdown: str) -> str:
    """Remove per-section ``## 参考文献`` / ``## References`` blocks before assembly."""
    if not markdown:
        return markdown
    return _EMBEDDED_BIB_RE.sub("", markdown).strip()


@dataclass
class CitationResult:
    body: str
    bibliography: str
    cited_source_ids: list[str]
    unknown_source_ids: list[str]
    marker_residue: list[str]
    figure_warnings: list[str]


class CitationResolver:
    """Replace stable ``[S:12hex]`` markers with sequential numbered references."""

    _FIGURE_PATH_PLACEHOLDERS = frozenset(
        {"figure_path", "output_path", "path", "caption", "name.png", "figures/name.png"}
    )

    def __init__(self, report_language: str | None = None) -> None:
        self._report_language = report_language

    def bibliography_header(self, lang: str | None = None) -> str:
        effective = lang or self._report_language
        if effective and effective in _BIBLIOGRAPHY_HEADERS:
            return _BIBLIOGRAPHY_HEADERS[effective]
        return "## References"

    def _resolve_markers(
        self,
        body: str,
        registry: dict[str, dict],
    ) -> CitationResult:
        source_to_num: dict[str, int] = {}
        next_num = 1
        unknown_source_ids: list[str] = []

        def replacer(match: re.Match) -> str:
            nonlocal next_num
            source_id = match.group(1)
            if source_id not in registry:
                unknown_source_ids.append(source_id)
                return ""
            if source_id not in source_to_num:
                source_to_num[source_id] = next_num
                next_num += 1
            return f"[{source_to_num[source_id]}]"

        resolved = SOURCE_CITE_RE.sub(replacer, body)
        marker_residue = SOURCE_MARKER_RE.findall(resolved)

        bib_header = self.bibliography_header()
        bib_lines = [bib_header, ""]
        for source_id, num in sorted(source_to_num.items(), key=lambda x: x[1]):
            info = registry[source_id]
            url = str(info.get("url") or "")
            title = str(info.get("title") or url)
            if title.startswith("**URL**") or title.startswith("http"):
                title = url
            bib_lines.append(f"[{num}] {title} — {url}")

        return CitationResult(
            body=resolved,
            bibliography="\n".join(bib_lines),
            cited_source_ids=list(source_to_num),
            unknown_source_ids=list(dict.fromkeys(unknown_source_ids)),
            marker_residue=marker_residue,
            figure_warnings=[],
        )

    def _normalize_figures(
        self, body: str, *, output_dir: Path | None = None
    ) -> tuple[str, list[str]]:
        warnings: list[str] = []
        figure_num = 0
        figure_label = "图" if self._report_language == "zh" else "Figure"
        seen_paths: set[str] = set()

        def replacer(match: re.Match) -> str:
            nonlocal figure_num
            path = match.group(2).strip()
            normalized_path = path.lstrip("/") if not path.startswith("http") else path

            if path.startswith("http"):
                if path in seen_paths:
                    warnings.append(f"dropped duplicate figure reference: {path}")
                    return ""
                seen_paths.add(path)
                figure_num += 1
                caption = match.group(1).strip()
                numbered_caption = (
                    f"{figure_label} {figure_num}: {caption}"
                    if caption
                    else f"{figure_label} {figure_num}"
                )
                return f"![{numbered_caption}]({path})"

            is_placeholder = (
                path in self._FIGURE_PATH_PLACEHOLDERS
                or normalized_path in self._FIGURE_PATH_PLACEHOLDERS
            )
            if is_placeholder:
                warnings.append(f"dropped broken figure reference: {normalized_path}")
                return ""

            if output_dir is not None:
                candidate = output_dir / normalized_path
                if not candidate.exists():
                    exts = (".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp")
                    is_bare = "/" not in normalized_path
                    probes: list[Path] = [output_dir / (normalized_path + ext) for ext in exts]
                    if is_bare:
                        probes.append(output_dir / "figures" / normalized_path)
                        probes.extend(
                            output_dir / "figures" / (normalized_path + ext) for ext in exts
                        )
                    recovered = next((p for p in probes if p.exists()), None)
                    if recovered is None:
                        warnings.append(f"dropped broken figure reference: {normalized_path}")
                        return ""
                    normalized_path = str(recovered.relative_to(output_dir))

            if normalized_path in seen_paths:
                warnings.append(f"dropped duplicate figure reference: {normalized_path}")
                return ""
            seen_paths.add(normalized_path)

            figure_num += 1
            caption = match.group(1).strip()
            numbered_caption = (
                f"{figure_label} {figure_num}: {caption}"
                if caption
                else f"{figure_label} {figure_num}"
            )
            return f"![{numbered_caption}]({normalized_path})"

        cleaned = _MD_IMAGE_RE.sub(replacer, body)
        cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned, warnings

    def resolve(
        self,
        body: str,
        registry: dict[str, dict],
        *,
        output_dir: str | Path | None = None,
    ) -> CitationResult:
        body = normalize_draft_citations(body)
        body = strip_embedded_bibliography(body)
        body = _ORPHAN_NUM_RE.sub("", body)
        body, figure_warnings = self._normalize_figures(
            body,
            output_dir=Path(output_dir) if output_dir is not None else None,
        )
        result = self._resolve_markers(body, registry)
        result.figure_warnings.extend(figure_warnings)
        return result


__all__ = [
    "CitationResolver",
    "CitationResult",
    "count_bibliography_entries",
    "normalize_draft_citations",
    "strip_embedded_bibliography",
]
