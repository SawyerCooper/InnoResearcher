"""Deterministic source identity, citation index, chunking, and output filtering."""

from __future__ import annotations

from innoresearcher.core.sources.chunking import (
    SourceTextChunk,
    build_chunk_id,
    parse_chunk_id,
    split_source_text,
)
from innoresearcher.core.sources.citation_index import (
    SOURCE_CITE_RE,
    SOURCE_ID_PATTERN,
    SOURCE_ID_RE,
    SOURCE_MARKER_RE,
    SourceRegistryIndex,
    as_source_registry_index,
    build_source_registry_index,
    project_evidence_sources,
    source_id_for_registry_url,
    source_id_for_url,
    source_id_from_reference,
    validate_registry_sources,
)
from innoresearcher.core.sources.identity import (
    SourceIdentity,
    extract_doi,
    extract_source_identifiers,
    normalized_author_keys,
    significant_title_tokens,
    source_family_id,
    source_url_key,
    split_author_string,
    title_fingerprint,
)
from innoresearcher.core.sources.output_filter import (
    OutputFilterResult,
    filter_output_markdown,
)
from innoresearcher.core.sources.registry import (
    SOURCE_REGISTRY_REL,
    SOURCE_REGISTRY_VERSION,
    SourceRegistryStore,
)

__all__ = [
    "OutputFilterResult",
    "SOURCE_CITE_RE",
    "SOURCE_ID_PATTERN",
    "SOURCE_ID_RE",
    "SOURCE_MARKER_RE",
    "SOURCE_REGISTRY_REL",
    "SOURCE_REGISTRY_VERSION",
    "SourceIdentity",
    "SourceRegistryIndex",
    "SourceRegistryStore",
    "SourceTextChunk",
    "as_source_registry_index",
    "build_chunk_id",
    "build_source_registry_index",
    "extract_doi",
    "extract_source_identifiers",
    "filter_output_markdown",
    "normalized_author_keys",
    "parse_chunk_id",
    "project_evidence_sources",
    "significant_title_tokens",
    "source_family_id",
    "source_id_for_registry_url",
    "source_id_for_url",
    "source_id_from_reference",
    "source_url_key",
    "split_author_string",
    "split_source_text",
    "title_fingerprint",
    "validate_registry_sources",
]
