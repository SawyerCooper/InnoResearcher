"""Pluggable multi-source retrieval subsystem with ReplayCache and offline RL hooks."""

from __future__ import annotations

from innoresearcher.plugins.retrieval.bootstrap import (
    build_registry_from_config,
    settings_from_config,
)
from innoresearcher.plugins.retrieval.cache import (
    CacheMode,
    OfflineRetriever,
    ReplayCache,
    ReplayCacheMissError,
    canonical_cache_key,
)
from innoresearcher.plugins.retrieval.exa_client import ExaClient, resolve_exa_api_key
from innoresearcher.plugins.retrieval.fetcher import (
    FetchedDocument,
    FetchStatus,
    FetchStrategy,
    WebFetcher,
    focus_extract_text,
    tokenize_bilingual,
)
from innoresearcher.plugins.retrieval.manager import RetrievalManager, item_to_identity_payload
from innoresearcher.plugins.retrieval.models import (
    ContentMode,
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    RetrievalResult,
    SourceIdentity,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import (
    AdapterAvailability,
    AdapterRegistry,
    build_adapter_catalog,
)
from innoresearcher.plugins.retrieval.toolkit import ResearchToolkit, RetrievedSource
from innoresearcher.plugins.retrieval.url_resolver import (
    extract_alt_fetch_urls,
    resolve_fetch_candidates,
)

__all__ = [
    "AdapterAvailability",
    "AdapterRegistry",
    "CacheMode",
    "ContentMode",
    "ExaClient",
    "FetchStatus",
    "FetchStrategy",
    "FetchedDocument",
    "OfflineRetriever",
    "ReplayCache",
    "ReplayCacheMissError",
    "ResearchToolkit",
    "RetrievalCapabilities",
    "RetrievalItem",
    "RetrievalManager",
    "RetrievalRequest",
    "RetrievalResult",
    "RetrievedSource",
    "SourceIdentity",
    "SourceType",
    "WebFetcher",
    "build_adapter_catalog",
    "build_registry_from_config",
    "canonical_cache_key",
    "extract_alt_fetch_urls",
    "focus_extract_text",
    "item_to_identity_payload",
    "resolve_exa_api_key",
    "resolve_fetch_candidates",
    "settings_from_config",
    "tokenize_bilingual",
]
