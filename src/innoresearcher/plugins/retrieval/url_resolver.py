"""Open-access full-text URL resolution for academic and web retrieval items."""

from __future__ import annotations

import re
from typing import Any

_ARXIV_ABS_RE = re.compile(
    r"https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5}(?:v\d+)?|[a-z\-]+/[0-9]{7})(?:\.pdf)?",
    re.IGNORECASE,
)
_ARXIV_DOI_RE = re.compile(r"10\.48550/arxiv\.([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", re.IGNORECASE)
_PMC_ID_RE = re.compile(r"(?:PMC)?(\d{5,9})", re.IGNORECASE)
_SPA_LANDING_DOMAINS = (
    "semanticscholar.org/paper/",
    "pubmed.ncbi.nlm.nih.gov/",
    "doi.org/",
)


def _dedup_urls(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in urls:
        cleaned = (raw or "").strip()
        if not cleaned.startswith(("http://", "https://")):
            continue
        if cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out


def _arxiv_urls(arxiv_id: str) -> list[str]:
    cleaned = (arxiv_id or "").strip().removeprefix("arXiv:").removeprefix("arxiv:").strip()
    if not cleaned:
        return []
    return [
        f"https://arxiv.org/html/{cleaned}",
        f"https://arxiv.org/pdf/{cleaned}.pdf",
    ]


def _pmc_url(pmc_raw: str) -> str:
    match = _PMC_ID_RE.fullmatch((pmc_raw or "").strip())
    if not match:
        return ""
    return f"https://pmc.ncbi.nlm.nih.gov/articles/PMC{match.group(1)}/"


def extract_alt_fetch_urls(url: str, metadata: dict[str, Any] | None = None) -> list[str]:
    """Derive open-access full-text HTML/PDF candidates from URL and adapter metadata."""
    meta = metadata or {}
    candidates: list[str] = []

    pdf_url = str(meta.get("pdf_url") or "").strip()
    if pdf_url:
        candidates.append(pdf_url)

    ext_ids = meta.get("external_ids") if isinstance(meta.get("external_ids"), dict) else {}
    arxiv_id = str(
        ext_ids.get("ArXiv")
        or ext_ids.get("arxiv")
        or meta.get("arxiv_id")
        or ""
    ).strip()
    if not arxiv_id:
        abs_match = _ARXIV_ABS_RE.search(url or "")
        if abs_match:
            arxiv_id = abs_match.group(1)
    if not arxiv_id:
        doi_raw = str(ext_ids.get("DOI") or meta.get("doi") or url or "")
        doi_match = _ARXIV_DOI_RE.search(doi_raw)
        if doi_match:
            arxiv_id = doi_match.group(1)
    if arxiv_id:
        candidates.extend(_arxiv_urls(arxiv_id))

    pmc_raw = str(
        ext_ids.get("PubMedCentral")
        or ext_ids.get("PMC")
        or meta.get("pmc_id")
        or ""
    ).strip()
    if pmc_raw:
        pmc_link = _pmc_url(pmc_raw)
        if pmc_link:
            candidates.append(pmc_link)

    return [u for u in _dedup_urls(candidates) if u != (url or "").strip()]


def is_low_yield_landing_url(url: str) -> bool:
    """Return True for JS-SPA / abstract-only landing pages that should trail open-access links."""
    lowered = (url or "").casefold()
    return any(marker in lowered for marker in _SPA_LANDING_DOMAINS)


def resolve_fetch_candidates(primary_url: str, alt_urls: list[str] | None = None) -> list[str]:
    """Order fetch URLs so open-access HTML/PDF precede JS-SPA landing pages."""
    alts = list(alt_urls or [])
    if is_low_yield_landing_url(primary_url) or _ARXIV_ABS_RE.search(primary_url or ""):
        ordered = [*alts, primary_url]
    else:
        ordered = [primary_url, *alts]
    return _dedup_urls(ordered)


__all__ = [
    "extract_alt_fetch_urls",
    "is_low_yield_landing_url",
    "resolve_fetch_candidates",
]
