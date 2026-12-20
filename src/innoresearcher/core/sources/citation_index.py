"""Stable 12-hex source identifiers and read-only citation registry indexing."""

from __future__ import annotations

import hashlib
import re
import time
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from innoresearcher.core.sources.identity import source_url_key

SOURCE_ID_PATTERN = r"[0-9a-f]{12}"
SOURCE_ID_RE = re.compile(rf"^{SOURCE_ID_PATTERN}$")
SOURCE_CITE_RE = re.compile(rf"\[S:({SOURCE_ID_PATTERN})\]")
SOURCE_MARKER_RE = re.compile(r"\[S:([^\]]*)\]")

_REQUIRED_SOURCE_FIELDS = frozenset({"url", "title", "source_family_id"})
_URL_RE = re.compile(r"https?://[^\s)\]>]+")
_RAW_URL_LINE_RE = re.compile(r"(?m)^\*\*URL\*\*:\s*(\S+)\s*$")
_FLEXIBLE_BRACKET_ID_RE = re.compile(r"\[\s*[sS]\s*:\s*([0-9A-Fa-f]{12})\s*\]")
_FLEXIBLE_PREFIX_ID_RE = re.compile(r"[sS]\s*:\s*([0-9A-Fa-f]{12})")
_FLEXIBLE_BARE_ID_RE = re.compile(r"([0-9A-Fa-f]{12})")
_PREFIX_STRIP_RE = re.compile(r"^[sS]\s*:\s*")


def source_id_from_reference(reference: str) -> str:
    """Normalize displayed source syntax; registry admission remains caller-owned."""
    value = (reference or "").strip()
    for pattern in (_FLEXIBLE_BRACKET_ID_RE, _FLEXIBLE_PREFIX_ID_RE, _FLEXIBLE_BARE_ID_RE):
        match = pattern.fullmatch(value)
        if match is not None:
            return match.group(1).lower()
    return _PREFIX_STRIP_RE.sub("", value).strip().lower()


def source_id_for_url(url: str) -> str:
    """Return the deterministic 12-hex citation id for one normalized URL."""
    key = source_url_key(url)
    if not key:
        raise ValueError(f"cannot derive source id from invalid URL: {url!r}")
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def validate_registry_sources(sources: Any) -> dict[str, dict[str, Any]]:
    """Validate a flat ``{source_id: {url, title, source_family_id, ...}}`` mapping."""
    if not isinstance(sources, dict) or not sources:
        raise ValueError("source registry must be a non-empty mapping")
    normalized_keys: dict[str, str] = {}
    validated: dict[str, dict[str, Any]] = {}
    for source_id, raw_info in sources.items():
        if not isinstance(source_id, str) or SOURCE_ID_RE.fullmatch(source_id) is None:
            raise ValueError(f"invalid source id: {source_id!r}")
        if not isinstance(raw_info, dict):
            raise ValueError(f"source {source_id} entry must be an object")
        missing = _REQUIRED_SOURCE_FIELDS - set(raw_info)
        if missing:
            raise ValueError(f"source {source_id} missing required fields: {sorted(missing)}")
        if any(not isinstance(raw_info.get(name), str) for name in _REQUIRED_SOURCE_FIELDS):
            raise ValueError(f"source {source_id} required fields must all be strings")
        url = raw_info["url"].strip()
        key = source_url_key(url)
        if not key or source_id_for_url(url) != source_id:
            raise ValueError(f"source {source_id} does not match its URL")
        prior = normalized_keys.setdefault(key, source_id)
        if prior != source_id:
            raise ValueError(
                f"normalized URL is registered under two source ids: {prior}, {source_id}"
            )
        validated[source_id] = dict(raw_info)
    return validated


@dataclass(frozen=True, slots=True)
class SourceRegistryIndex:
    """Immutable, once-built lookup view over a validated source registry."""

    sources: Mapping[str, Mapping[str, Any]]
    by_normalized_url: Mapping[str, str]
    build_seconds: float = 0.0
    _query_counter: list[int] | None = None

    def source_id_for_url(self, url: str) -> str | None:
        if self._query_counter is not None:
            self._query_counter[0] += 1
        key = source_url_key(url)
        return self.by_normalized_url.get(key) if key else None

    def family_for(self, source_id: str) -> str:
        info = self.sources.get(source_id) or {}
        return str(info.get("source_family_id") or f"source:{source_id}")

    @property
    def url_query_count(self) -> int:
        return self._query_counter[0] if self._query_counter is not None else 0


def build_source_registry_index(
    registry: Mapping[str, Mapping[str, Any]],
) -> SourceRegistryIndex:
    started = time.perf_counter()
    lookup: dict[str, str] = {}
    for source_id, info in registry.items():
        key = source_url_key(str(info.get("url") or ""))
        if key:
            lookup[key] = source_id
    immutable_sources = {
        str(source_id): MappingProxyType(dict(info))
        for source_id, info in registry.items()
    }
    return SourceRegistryIndex(
        sources=MappingProxyType(immutable_sources),
        by_normalized_url=MappingProxyType(lookup),
        build_seconds=time.perf_counter() - started,
        _query_counter=[0],
    )


def as_source_registry_index(
    registry: SourceRegistryIndex | Mapping[str, Mapping[str, Any]],
) -> SourceRegistryIndex:
    return (
        registry
        if isinstance(registry, SourceRegistryIndex)
        else build_source_registry_index(registry)
    )


def source_id_for_registry_url(
    url: str,
    registry: SourceRegistryIndex,
) -> str | None:
    return registry.source_id_for_url(url)


def project_evidence_sources(
    text: str,
    registry: SourceRegistryIndex | Mapping[str, Mapping[str, Any]],
) -> str:
    """Hide full evidence URLs from an LLM and expose only registered ``[S:12hex]`` ids."""
    if not text:
        return text
    lookup = as_source_registry_index(registry).by_normalized_url

    def marker(url: str) -> str:
        key = source_url_key(url.rstrip(".,;:!?，。；：！？"))
        source_id = lookup.get(key) if key else None
        return f"[S:{source_id}]" if source_id else "[external link omitted]"

    projected = _RAW_URL_LINE_RE.sub(
        lambda match: f"**Source ID**: {marker(match.group(1))}",
        text,
    )
    projected = _URL_RE.sub(lambda match: marker(match.group(0)), projected)
    return projected


__all__ = [
    "SOURCE_CITE_RE",
    "SOURCE_ID_PATTERN",
    "SOURCE_ID_RE",
    "SOURCE_MARKER_RE",
    "SourceRegistryIndex",
    "as_source_registry_index",
    "build_source_registry_index",
    "project_evidence_sources",
    "source_id_for_registry_url",
    "source_id_for_url",
    "source_id_from_reference",
    "validate_registry_sources",
]
