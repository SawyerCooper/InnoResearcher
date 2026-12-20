"""Deterministic source identity and source-family normalization."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from urllib.parse import unquote, urlparse, urlunparse

from innoresearcher.core.models import SourceIdentityPayload

_DOI_RE = re.compile(r"\b10\.\d{4,9}/[^\s\"'<>]+", re.IGNORECASE)
_PMID_URL_RE = re.compile(r"(?:pubmed\.ncbi\.nlm\.nih\.gov|/pubmed)/(\d{5,10})", re.IGNORECASE)
_PMCID_RE = re.compile(r"\bPMC\d{5,10}\b", re.IGNORECASE)
_WORKING_PAPER_RE = re.compile(
    r"\b(?P<series>[A-Za-z][A-Za-z0-9& ._-]{1,40}?)\s+"
    r"(?:working\s+paper|discussion\s+paper)(?:\s+(?:series|no\.?))?\s*"
    r"(?P<number>\d{2,8})\b",
    re.IGNORECASE,
)
_PLOS_ARTICLE_DERIVATIVE_RE = re.compile(
    r"^(10\.1371/journal\.[a-z0-9]+\.\d+)(?:\.[a-z]\d+)$",
    re.IGNORECASE,
)
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_INITIAL_TOKEN_RE = re.compile(r"^[A-Za-z]\.?$")
_MIN_TITLE_TOKENS = 4
_WEAK_TITLE_WORDS = {
    "a",
    "an",
    "and",
    "as",
    "at",
    "by",
    "for",
    "from",
    "home",
    "in",
    "index",
    "of",
    "on",
    "or",
    "pdf",
    "the",
    "to",
    "untitled",
    "with",
    "document",
    "report",
    "article",
    "abstract",
    "full",
    "text",
}


@dataclass(frozen=True, slots=True)
class SourceIdentity:
    url: str = ""
    title: str = ""
    normalized_url: str = ""
    domain: str = ""
    doi: str = ""
    authors: tuple[str, ...] = ()
    identifiers: tuple[tuple[str, str], ...] = ()
    source_family_id: str = ""
    kind: str = "web"

    @classmethod
    def from_url_title(
        cls,
        url: str = "",
        title: str = "",
        *,
        authors: list[str] | tuple[str, ...] | str | None = None,
        identifiers: dict[str, str] | None = None,
    ) -> SourceIdentity:
        normalized_url = source_url_key(url)
        parsed = urlparse(normalized_url) if normalized_url else None
        domain = (parsed.netloc if parsed else "").removeprefix("www.")
        extracted_identifiers = extract_source_identifiers(" ".join([url or "", title or ""]))
        for key, value in (identifiers or {}).items():
            clean_key = str(key).strip().lower()
            clean_value = str(value).strip()
            if clean_key and clean_value:
                extracted_identifiers[clean_key] = clean_value
        doi = extract_doi(extracted_identifiers.get("doi") or " ".join([url or "", title or ""]))
        if doi:
            extracted_identifiers["doi"] = doi
        family_id = source_family_id(title=title, url=url, doi=doi)
        return cls(
            url=(url or "").strip(),
            title=(title or "").strip(),
            normalized_url=normalized_url,
            domain=domain,
            doi=doi,
            authors=tuple(_normalize_author_values(authors)),
            identifiers=tuple(sorted(extracted_identifiers.items())),
            source_family_id=family_id,
            kind=_infer_kind(url, doi),
        )

    def model_dump(self, *, adapter_id: str = "") -> dict:
        identifiers = dict(self.identifiers)
        accession = next(
            (
                value
                for key, value in identifiers.items()
                if key in {"accession", "dataset", "dataset-id", "external-id"}
            ),
            "",
        )
        canonical_value = self.normalized_url or self.doi or accession
        scheme = "url" if self.normalized_url else "doi" if self.doi else "accession" if accession else ""
        return {
            "scheme": scheme,
            "canonical_value": canonical_value,
            "resolvable_uri": self.normalized_url or (f"https://doi.org/{self.doi}" if self.doi else None),
            "publisher": self.domain or None,
            "accession": accession,
            "url": self.url,
            "title": self.title,
            "normalized_url": self.normalized_url,
            "domain": self.domain,
            "doi": self.doi,
            "authors": list(self.authors),
            "identifiers": identifiers,
            "source_family_id": self.source_family_id,
            "kind": self.kind,
            "adapter_id": adapter_id,
        }

    def payload(self, *, adapter_id: str = "") -> SourceIdentityPayload:
        return SourceIdentityPayload(**self.model_dump(adapter_id=adapter_id))


def source_url_key(url: str) -> str:
    """Normalize a URL for source identity and registry lookup."""
    raw = (url or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    except ValueError:
        return ""
    netloc = (parsed.netloc or "").lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = unquote(parsed.path or "")
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    if not path:
        path = "/"
    scheme = parsed.scheme.lower() if parsed.scheme else "https"
    if scheme in ("http", "https"):
        scheme = "https"
    return urlunparse((scheme, netloc, path, parsed.params, parsed.query, ""))


def extract_doi(text: str) -> str:
    candidate = (text or "").strip()
    if not candidate:
        return ""
    candidate = unquote(candidate)
    match = _DOI_RE.search(candidate)
    if not match:
        return ""
    doi = match.group(0).strip().lower()
    doi = doi.removeprefix("doi:")
    doi = doi.rstrip(").,;]}>")
    return _normalize_doi_family(doi)


def extract_source_identifiers(text: str) -> dict[str, str]:
    """Extract stable publication identifiers from metadata or document headers."""
    candidate = unquote(str(text or ""))
    if not candidate:
        return {}
    identifiers: dict[str, str] = {}
    doi = extract_doi(candidate)
    if doi:
        identifiers["doi"] = doi
    pmid = _PMID_URL_RE.search(candidate)
    if pmid:
        identifiers["pmid"] = pmid.group(1)
    pmcid = _PMCID_RE.search(candidate)
    if pmcid:
        identifiers["pmcid"] = pmcid.group(0).upper()
    working_paper = _WORKING_PAPER_RE.search(candidate)
    if working_paper:
        series = "-".join(_TOKEN_RE.findall(working_paper.group("series").lower()))
        identifiers["working-paper"] = f"{series}:{working_paper.group('number')}"
    return identifiers


def source_family_id(*, title: str = "", url: str = "", doi: str = "") -> str:
    normalized_doi = _normalize_doi_family(doi or extract_doi(url))
    if normalized_doi:
        return f"doi:{normalized_doi}"
    fingerprint = title_fingerprint(title)
    if fingerprint:
        return f"title:{fingerprint}"
    normalized_url = source_url_key(url)
    if normalized_url:
        return f"url:{normalized_url}"
    return "unknown:" + hashlib.sha1((title or url or "unknown").encode("utf-8")).hexdigest()[:12]


def title_fingerprint(title: str) -> str:
    tokens = _title_tokens(title)
    if len(tokens) < _MIN_TITLE_TOKENS:
        return ""
    if len(set(tokens) - _WEAK_TITLE_WORDS) < 3:
        return ""
    return "-".join(tokens[:16])


def significant_title_tokens(title: str) -> list[str]:
    """Content-bearing title tokens, dropping generic stopwords."""
    tokens = _title_tokens(title)
    return [tok for tok in tokens if tok not in _WEAK_TITLE_WORDS]


def normalized_author_keys(authors: list[str] | tuple[str, ...] | str | None) -> set[str]:
    """Return conservative surname keys for deterministic author matching."""
    keys: set[str] = set()
    for author in _normalize_author_values(authors):
        tokens = _TOKEN_RE.findall(author.casefold())
        if not tokens:
            continue
        surname = tokens[0] if "," in author else tokens[-1]
        if len(surname) >= 3:
            keys.add(surname)
    return keys


def _normalize_doi_family(doi: str) -> str:
    value = (doi or "").strip().lower()
    value = value.removeprefix("https://doi.org/")
    value = value.removeprefix("http://doi.org/")
    value = value.removeprefix("doi.org/")
    value = value.removeprefix("doi:")
    value = value.rstrip(").,;]}>")
    if not value:
        return ""
    plos = _PLOS_ARTICLE_DERIVATIVE_RE.match(value)
    if plos:
        return plos.group(1)
    return value


def split_author_string(text: str) -> list[str]:
    """Split one raw author byline into individual author names."""
    candidate = (text or "").strip()
    if not candidate:
        return []
    if re.search(r";|\band\b|&", candidate, re.IGNORECASE):
        return [
            part.strip()
            for part in re.split(r"\s*(?:;|\band\b|&)\s*", candidate, flags=re.IGNORECASE)
            if part.strip()
        ]
    if "," not in candidate:
        return [candidate]
    parts = [part.strip() for part in candidate.split(",") if part.strip()]
    if len(parts) <= 1:
        return parts
    if len(parts) == 2:
        second_tokens = parts[1].split()
        looks_like_given_name_or_initial = len(second_tokens) == 1 and (
            _INITIAL_TOKEN_RE.match(parts[1]) or len(parts[1]) < 4
        )
        if looks_like_given_name_or_initial or (len(parts[0].split()) > 1 and len(second_tokens) <= 1):
            return [f"{parts[0]}, {parts[1]}"]
        return parts
    if len(parts) % 2 == 0 and all(
        len(parts[i]) > 1 and _INITIAL_TOKEN_RE.match(parts[i + 1])
        for i in range(0, len(parts), 2)
    ):
        return [f"{parts[i]}, {parts[i + 1]}" for i in range(0, len(parts), 2)]
    return parts


def _normalize_author_values(
    authors: list[str] | tuple[str, ...] | str | None,
) -> list[str]:
    if authors is None:
        return []
    if isinstance(authors, str):
        raw_values = split_author_string(authors)
    else:
        raw_values = [str(value) for value in authors]
    values: list[str] = []
    seen: set[str] = set()
    for raw in raw_values:
        value = re.sub(r"\s+", " ", raw).strip(" ,;\t\r\n")
        key = value.casefold()
        if not value or key in seen:
            continue
        seen.add(key)
        values.append(value)
    return values


def _title_tokens(title: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall((title or "").lower()) if len(tok) > 1]


def _infer_kind(url: str, doi: str) -> str:
    lowered = (url or doi or "").lower()
    if re.search(r"\.[gst]\d+$", doi or ""):
        return "supplement"
    if lowered.endswith(".pdf") or "/pdf" in lowered:
        return "pdf"
    if ".g" in lowered and "doi.org/" in lowered:
        return "figure"
    if ".s" in lowered and "doi.org/" in lowered:
        return "supplement"
    return "web"


__all__ = [
    "SourceIdentity",
    "SourceIdentityPayload",
    "extract_doi",
    "extract_source_identifiers",
    "normalized_author_keys",
    "significant_title_tokens",
    "source_family_id",
    "source_url_key",
    "split_author_string",
    "title_fingerprint",
]
