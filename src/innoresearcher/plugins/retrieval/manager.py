"""Unified async retrieval manager: adapter routing, ReplayCache, URL filtering, and dedup."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any

from loguru import logger

from innoresearcher.config import RetrievalConfig
from innoresearcher.core.logging import sanitize_log_text, summarize_error
from innoresearcher.core.models import SourceIdentityPayload
from innoresearcher.core.sources.identity import SourceIdentity as DomainSourceIdentity
from innoresearcher.plugins.retrieval.bootstrap import build_registry_from_config
from innoresearcher.plugins.retrieval.cache import (
    OfflineRetriever,
    ReplayCache,
    ReplayCacheMissError,
)
from innoresearcher.plugins.retrieval.models import (
    ContentMode,
    RetrievalItem,
    RetrievalRequest,
    RetrievalResult,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry


def _compile_url_patterns(patterns: list[str]) -> tuple[re.Pattern[str], ...]:
    compiled: list[re.Pattern[str]] = []
    for raw in patterns:
        cleaned = raw.strip()
        if not cleaned:
            continue
        try:
            compiled.append(re.compile(cleaned, re.IGNORECASE))
        except re.error:
            compiled.append(re.compile(re.escape(cleaned), re.IGNORECASE))
    return tuple(compiled)


def _matches_excluded(url: str, patterns: tuple[re.Pattern[str], ...]) -> bool:
    if not url or not patterns:
        return False
    return any(pattern.search(url) is not None for pattern in patterns)


def item_to_identity_payload(
    item: RetrievalItem,
    *,
    adapter_id: str = "",
) -> SourceIdentityPayload:
    """Bridge one ``RetrievalItem`` into InnoResearcher's canonical ``SourceIdentityPayload``."""
    authors = item.metadata.get("authors")
    doi = str(item.metadata.get("doi") or "").strip()
    identifiers = {"doi": doi} if doi else None
    domain_identity = DomainSourceIdentity.from_url_title(
        url=item.url,
        title=item.title,
        authors=authors if isinstance(authors, (list, tuple, str)) else None,
        identifiers=identifiers,
    )
    resolved_adapter = adapter_id or str(item.metadata.get("adapter_id") or "")
    return domain_identity.payload(adapter_id=resolved_adapter)


class RetrievalManager:
    """High-level retrieval entry point owning ReplayCache, URL exclusion, and dedup."""

    def __init__(
        self,
        config: RetrievalConfig | None = None,
        *,
        registry: AdapterRegistry | None = None,
        cache: ReplayCache | None = None,
        offline_retriever: OfflineRetriever | None = None,
        env: dict[str, str] | None = None,
        base_dir: str | Path | None = None,
    ) -> None:
        self.config = config or RetrievalConfig()
        self.registry = registry or build_registry_from_config(self.config, env=env)
        if cache is not None:
            self.cache = cache
        else:
            cache_path = Path(self.config.cache_path)
            if base_dir is not None and not cache_path.is_absolute():
                cache_path = Path(base_dir) / cache_path
            self.cache = ReplayCache(cache_path, mode=self.config.cache_mode)
        self.offline_retriever = offline_retriever
        self._excluded_patterns = _compile_url_patterns(self.config.excluded_url_patterns)

    def resolve_adapter_id(self, requested_id: str) -> str:
        """Map provider-neutral ``'web'`` alias to ``'exa'`` (falling back to ``'ddg'``)."""
        cleaned = requested_id.strip()
        if cleaned == "web":
            if self.registry.availability("exa").available:
                return "exa"
            if self.registry.contains("ddg"):
                return "ddg"
            return "exa"
        return cleaned

    def _filter_items(self, items: list[RetrievalItem]) -> tuple[list[RetrievalItem], int]:
        if not self._excluded_patterns:
            return items, 0
        kept: list[RetrievalItem] = []
        filtered = 0
        for item in items:
            if _matches_excluded(item.url, self._excluded_patterns):
                filtered += 1
                continue
            kept.append(item)
        return kept, filtered

    async def search_adapter(
        self,
        adapter_id: str,
        query: str,
        *,
        limit: int = 8,
        content_mode: ContentMode = "native",
        timeout_seconds: float | None = None,
        metadata: dict[str, Any] | None = None,
        strict_replay: bool = False,
    ) -> RetrievalResult:
        """Execute one adapter query with ReplayCache and optional URL-pattern exclusion."""
        effective_id = self.resolve_adapter_id(adapter_id)
        request = RetrievalRequest(
            query=query,
            content_mode=content_mode,
            limit=limit,
            timeout_seconds=timeout_seconds or self.config.http_timeout,
            metadata=dict(metadata or {}),
        )

        if self.offline_retriever is not None:
            result = await self.offline_retriever.retrieve(request, adapter_id=effective_id)
            kept, filtered_count = self._filter_items(result.items)
            return result.model_copy(
                update={
                    "items": kept,
                    "metadata": {
                        **result.metadata,
                        "adapter_id": effective_id,
                        "offline": True,
                        "filtered_url_count": filtered_count,
                    },
                }
            )

        cached = self.cache.get(effective_id, request)
        if cached is not None:
            kept, filtered_count = self._filter_items(cached.items)
            return cached.model_copy(
                update={
                    "items": kept,
                    "metadata": {
                        **cached.metadata,
                        "adapter_id": effective_id,
                        "filtered_url_count": filtered_count,
                    },
                }
            )

        if self.cache.mode == "replay_only":
            msg = f"replay_only cache miss for adapter={effective_id!r}, query={query!r}"
            if strict_replay:
                raise ReplayCacheMissError(msg)
            logger.warning(
                "[retrieval] replay_only miss adapter={} query={!r}",
                effective_id,
                sanitize_log_text(query, max_chars=80),
            )
            return RetrievalResult(
                request_id=request.request_id,
                items=[],
                success=False,
                errors=[msg],
                metadata={"adapter_id": effective_id, "cache_hit": False, "cache_mode": "replay_only"},
            )

        try:
            adapter = self.registry.create(effective_id, require_available=True)
        except Exception as exc:
            logger.opt(exception=exc).warning(
                "[retrieval] adapter unavailable adapter={} err={}",
                effective_id,
                summarize_error(exc),
            )
            return RetrievalResult(
                request_id=request.request_id,
                items=[],
                success=False,
                errors=[str(exc)],
                metadata={"adapter_id": effective_id, "cache_hit": False},
            )

        try:
            raw_result = await adapter.retrieve_async(request)
        except Exception as exc:
            logger.opt(exception=exc).warning(
                "[retrieval] adapter failed adapter={} query={!r} err={}",
                effective_id,
                sanitize_log_text(query, max_chars=80),
                summarize_error(exc),
            )
            return RetrievalResult(
                request_id=request.request_id,
                items=[],
                success=False,
                errors=[f"{type(exc).__name__}: {exc}"],
                metadata={"adapter_id": effective_id, "cache_hit": False},
            )
        finally:
            adapter.close()

        if not raw_result.success:
            logger.warning(
                "[retrieval] failed adapter={} query={!r} err={}",
                effective_id,
                sanitize_log_text(query, max_chars=80),
                sanitize_log_text("; ".join(raw_result.errors) or "unsuccessful", max_chars=200),
            )
        self.cache.put(effective_id, request, raw_result)
        kept, filtered_count = self._filter_items(raw_result.items)
        return raw_result.model_copy(
            update={
                "items": kept,
                "metadata": {
                    **raw_result.metadata,
                    "adapter_id": effective_id,
                    "cache_hit": False,
                    "filtered_url_count": filtered_count,
                },
            }
        )

    async def search(
        self,
        query: str,
        *,
        adapters: list[str] | None = None,
        limit: int = 8,
        content_mode: ContentMode = "native",
        timeout_seconds: float | None = None,
        metadata: dict[str, Any] | None = None,
        deduplicate: bool = True,
        strict_replay: bool = False,
    ) -> list[RetrievalResult]:
        """Fan out one query across one or more adapters concurrently."""
        target_adapters = adapters or list(self.config.default_adapters)
        results = await asyncio.gather(
            *(
                self.search_adapter(
                    aid,
                    query,
                    limit=limit,
                    content_mode=content_mode,
                    timeout_seconds=timeout_seconds,
                    metadata=metadata,
                    strict_replay=strict_replay,
                )
                for aid in target_adapters
            )
        )
        if not deduplicate:
            return list(results)

        seen_keys: set[str] = set()
        deduped: list[RetrievalResult] = []
        for res in results:
            unique_items: list[RetrievalItem] = []
            for item in res.items:
                payload = item_to_identity_payload(
                    item, adapter_id=str(res.metadata.get("adapter_id") or "")
                )
                dedup_key = payload.normalized_url or payload.source_family_id
                if dedup_key and dedup_key in seen_keys:
                    continue
                if dedup_key:
                    seen_keys.add(dedup_key)
                unique_items.append(item)
            deduped.append(res.model_copy(update={"items": unique_items}))
        return deduped


__all__ = [
    "RetrievalManager",
    "item_to_identity_payload",
]
