"""Two-primitive research retrieval toolkit: ``search(query, scope)`` and ``fetch(source_id)``."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from loguru import logger
from pydantic import BaseModel, ConfigDict, Field

from innoresearcher.core.logging import sanitize_log_text
from innoresearcher.core.sources.citation_index import source_id_for_url
from innoresearcher.core.sources.registry import SourceRegistryStore
from innoresearcher.core.text_io import atomic_write_text, read_text_safe
from innoresearcher.plugins.retrieval.fetcher import FetchedDocument, WebFetcher
from innoresearcher.plugins.retrieval.manager import RetrievalManager, item_to_identity_payload
from innoresearcher.plugins.retrieval.url_resolver import (
    extract_alt_fetch_urls,
    resolve_fetch_candidates,
)

SourceFetchState = Literal["pending", "full_text", "snippet_only", "failed"]

_WEB_BACKEND_IDS = frozenset({"exa", "ddg", "searxng"})
_KEYWORD_ADAPTER_IDS = frozenset(
    {"semantic_scholar", "pubmed", "pubchem", "nasa_ads", "openlibrary", "zenodo"}
)


class RetrievedSource(BaseModel):
    """Deduplicated source record tracked by ``ResearchToolkit`` during one run."""

    model_config = ConfigDict(extra="forbid")

    source_id: str
    url: str
    title: str = ""
    published: str = ""
    adapter_id: str = "web"
    source_family_id: str = ""
    snippet: str = ""
    score: float = 0.0
    has_full_text: bool = False
    content_path: str = ""
    alt_fetch_urls: list[str] = Field(default_factory=list)
    fetch_status: SourceFetchState = "pending"
    fetch_method: str = ""
    fetch_error: str = ""


def _merge_unique(first: list[str], second: list[str]) -> list[str]:
    merged = list(first)
    for item in second:
        if item and item not in merged:
            merged.append(item)
    return merged


class ResearchToolkit:
    """Clean two-primitive abstraction hiding 14+ adapters behind ``search`` & ``fetch``."""

    def __init__(
        self,
        *,
        retrieval_manager: RetrievalManager,
        fetcher: WebFetcher,
        registry_store: SourceRegistryStore,
        raw_dir: str | Path,
        default_fetch_max_chars: int = 18_000,
    ) -> None:
        self.retrieval_manager = retrieval_manager
        self.fetcher = fetcher
        self.registry_store = registry_store
        self.raw_dir = Path(raw_dir)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.default_fetch_max_chars = default_fetch_max_chars
        self._sources: dict[str, RetrievedSource] = {}

    def available_adapter_ids(self) -> list[str]:
        """Return currently available LLM-selectable adapter names (folding active web to ``'web'``)."""
        registry = self.retrieval_manager.registry
        catalog = registry.adapter_catalog(exclude=frozenset())
        names: list[str] = ["web"]
        for entry in catalog:
            aid = str(entry["adapter_id"])
            if aid in _WEB_BACKEND_IDS or aid in names:
                continue
            names.append(aid)
        return names

    def format_adapter_catalog(self) -> str:
        """Render concise LLM-readable routing guide straight from ``AdapterRegistry``."""
        registry = self.retrieval_manager.registry
        web_backend = self.retrieval_manager.resolve_adapter_id("web")
        lines = [
            f"- `web` (active backend: {web_backend}): General semantic web, official reports, news, and PDFs. "
            "Query style: natural-language or bilingual queries work well."
        ]
        for entry in registry.adapter_catalog(exclude=frozenset()):
            aid = str(entry["adapter_id"])
            if aid in _WEB_BACKEND_IDS:
                continue
            best = ", ".join(entry.get("best_for") or [])[:110]
            avoid = ", ".join(entry.get("not_for") or [])[:90]
            style = " Query style: 4-7 concise English keywords." if aid in _KEYWORD_ADAPTER_IDS else ""
            parts = [f"- `{aid}` ({entry.get('cost_tier', 'free')}): {entry['purpose']}"]
            if best:
                parts.append(f"Best for: {best}.")
            if avoid:
                parts.append(f"Avoid for: {avoid}.")
            lines.append(" ".join(parts) + style)
        return "\n".join(lines)

    def resolve_adapters(self, adapters: Sequence[str] | None) -> list[str]:
        """Map requested adapter names against the live registry; fall back to active ``web``."""
        raw = [a.strip().casefold() for a in (adapters or ()) if isinstance(a, str) and a.strip()]
        if self.retrieval_manager.offline_retriever is not None:
            return [raw[0]] if raw else ["web"]
        selected: list[str] = []
        registry = self.retrieval_manager.registry
        for name in raw:
            resolved = self.retrieval_manager.resolve_adapter_id(name)
            if registry.contains(resolved) and registry.availability(resolved).available:
                if resolved not in selected:
                    selected.append(resolved)
        if not selected:
            selected.append(self.retrieval_manager.resolve_adapter_id("web"))
        return selected

    async def search(
        self,
        query: str,
        *,
        adapters: Sequence[str] | None = None,
        limit: int = 8,
    ) -> list[RetrievedSource]:
        """Search across selected adapters, dedup, and register into ``SourceRegistryStore``."""
        resolved_adapters = self.resolve_adapters(adapters)
        fallback_label = resolved_adapters[0] if resolved_adapters else "web"
        results = await self.retrieval_manager.search(
            query,
            adapters=resolved_adapters,
            limit=limit,
            content_mode="highlights",
            deduplicate=True,
        )

        batch_sources: list[RetrievedSource] = []
        new_identities = []
        seen_batch_ids: set[str] = set()

        for res in results:
            adapter_id = str(res.metadata.get("adapter_id") or fallback_label)
            for item in res.items:
                url = (item.url or "").strip()
                if not url:
                    continue
                try:
                    sid = source_id_for_url(url)
                except ValueError:
                    continue
                if sid in seen_batch_ids:
                    continue
                seen_batch_ids.add(sid)

                payload = item_to_identity_payload(item, adapter_id=adapter_id)
                new_identities.append(payload)
                snippet = (item.content or "").strip()
                score = float(item.score) if isinstance(item.score, (int, float)) else 0.5
                published = str(item.metadata.get("published_at") or item.metadata.get("year") or "")
                alt_urls = extract_alt_fetch_urls(url, item.metadata)

                existing = self._sources.get(sid)
                if existing is None:
                    record = RetrievedSource(
                        source_id=sid,
                        url=url,
                        title=(item.title or url).strip(),
                        published=published,
                        adapter_id=adapter_id,
                        source_family_id=payload.source_family_id,
                        snippet=snippet,
                        score=score,
                        alt_fetch_urls=alt_urls,
                        fetch_status="snippet_only" if snippet else "pending",
                    )
                else:
                    merged_snippet = (
                        snippet if len(snippet) > len(existing.snippet) else existing.snippet
                    )
                    record = existing.model_copy(
                        update={
                            "snippet": merged_snippet,
                            "score": max(existing.score, score),
                            "alt_fetch_urls": _merge_unique(existing.alt_fetch_urls, alt_urls),
                        }
                    )
                self._sources[sid] = record
                batch_sources.append(record)

        if new_identities:
            self.registry_store.register(new_identities)
            self.registry_store.save_atomic()
        return batch_sources

    async def fetch(
        self,
        source_id: str,
        *,
        focus_query: str = "",
        max_chars: int | None = None,
    ) -> FetchedDocument:
        """Fetch full text via prioritized open-access candidates and persist cleanly to disk."""
        record = self._ensure_source_record(source_id)
        if record is None:
            return FetchedDocument(url="", status="failed", error=f"unknown_source_id:{source_id}")

        raw_path = self.raw_dir / f"{source_id}.md"
        if record.has_full_text and raw_path.is_file():
            existing_text = read_text_safe(raw_path)
            if existing_text:
                return FetchedDocument(
                    url=record.url,
                    status="cached",
                    method=record.fetch_method or "disk",
                    text=existing_text,
                    char_count=len(existing_text),
                    cached=True,
                )

        candidates = resolve_fetch_candidates(record.url, record.alt_fetch_urls)
        limit_chars = max_chars or self.default_fetch_max_chars
        last_doc = FetchedDocument(url=record.url, status="failed", error="no_fetch_candidates")
        for candidate_url in candidates:
            doc = await self.fetcher.fetch(
                candidate_url,
                focus_query=focus_query,
                max_chars=limit_chars,
            )
            last_doc = doc
            if doc.status in {"ok", "cached"} and doc.text.strip():
                atomic_write_text(raw_path, doc.text.strip() + "\n")
                method = doc.method or "fetched"
                if candidate_url != record.url:
                    method = f"{method}:open_access"
                self._sources[source_id] = record.model_copy(
                    update={
                        "has_full_text": True,
                        "content_path": str(raw_path),
                        "fetch_status": "full_text",
                        "fetch_method": method,
                        "fetch_error": "",
                    }
                )
                return doc

        fallback_state: SourceFetchState = "snippet_only" if record.snippet.strip() else "failed"
        if last_doc.status != "skipped":
            logger.warning(
                "[fetch] source={} fallback={} method={} err={}",
                source_id,
                fallback_state,
                last_doc.method or "-",
                sanitize_log_text(last_doc.error or last_doc.status, max_chars=160),
            )
        self._sources[source_id] = record.model_copy(
            update={
                "fetch_status": fallback_state,
                "fetch_method": last_doc.method,
                "fetch_error": last_doc.error[:160],
            }
        )
        return last_doc

    def _ensure_source_record(self, source_id: str) -> RetrievedSource | None:
        record = self._sources.get(source_id)
        if record is not None:
            return record
        info = self.registry_store.to_citation_registry().get(source_id)
        if info is None:
            return None
        url = str(info["url"])
        record = RetrievedSource(
            source_id=source_id,
            url=url,
            title=str(info.get("title") or url),
            source_family_id=str(info.get("source_family_id") or ""),
            adapter_id=str(info.get("adapter_id") or "web"),
            alt_fetch_urls=extract_alt_fetch_urls(url, info),
        )
        self._sources[source_id] = record
        return record

    def has_full_text(self, source_id: str) -> bool:
        """Return True when non-empty fetched full text is cached on disk (O(1) stat)."""
        raw_path = self.raw_dir / f"{source_id}.md"
        return raw_path.is_file() and raw_path.stat().st_size > 0

    def read_source_text(self, source_id: str) -> tuple[str, Literal["full_text", "snippet"]]:
        """Return persisted full text if fetched, otherwise the best search snippet."""
        raw_path = self.raw_dir / f"{source_id}.md"
        if raw_path.is_file():
            text = read_text_safe(raw_path).strip()
            if text:
                return text, "full_text"
        record = self._sources.get(source_id)
        return (record.snippet.strip() if record else ""), "snippet"

    def write_sources_overview(self, output_path: Path) -> None:
        """Write a human-readable Markdown audit table summarizing every retrieved source."""
        sources = sorted(
            self._sources.values(),
            key=lambda s: (0 if s.has_full_text else 1, -s.score, s.source_id),
        )
        full_count = sum(1 for s in sources if s.has_full_text)
        lines = [
            "# Sources Overview",
            "",
            f"- Total registered sources: **{len(sources)}**",
            f"- Full-text fetched: **{full_count}**",
            f"- Snippet-only / fallback: **{len(sources) - full_count}**",
            "",
            "| Source ID | Status | Adapter | Method | Chars | Title | Error |",
            "| :--- | :--- | :--- | :--- | ---: | :--- | :--- |",
        ]
        for src in sources:
            text, kind = self.read_source_text(src.source_id)
            title_clean = src.title.replace("|", "/").replace("\n", " ")[:68]
            err_clean = src.fetch_error.replace("|", "/").replace("\n", " ")[:48]
            lines.append(
                f"| `S:{src.source_id}` | {kind} | {src.adapter_id} | "
                f"{src.fetch_method or '-'} | {len(text)} | {title_clean} | {err_clean or '-'} |"
            )
        atomic_write_text(output_path, "\n".join(lines) + "\n")

    def get_source(self, source_id: str) -> RetrievedSource | None:
        return self._sources.get(source_id)

    def all_sources(self) -> dict[str, RetrievedSource]:
        return dict(self._sources)

    def hydrate_from_registry(self) -> None:
        """Restore known sources from persisted ``SourceRegistryStore`` (for ``--resume``)."""
        for sid, info in self.registry_store.to_citation_registry().items():
            if sid in self._sources:
                continue
            raw_path = self.raw_dir / f"{sid}.md"
            has_full = raw_path.is_file() and raw_path.stat().st_size > 0
            url = str(info["url"])
            self._sources[sid] = RetrievedSource(
                source_id=sid,
                url=url,
                title=str(info.get("title") or url),
                source_family_id=str(info.get("source_family_id") or ""),
                adapter_id=str(info.get("adapter_id") or "web"),
                has_full_text=has_full,
                content_path=str(raw_path) if has_full else "",
                alt_fetch_urls=extract_alt_fetch_urls(url, info),
                fetch_status="full_text" if has_full else "snippet_only",
            )


__all__ = [
    "ResearchToolkit",
    "RetrievedSource",
    "SourceFetchState",
]
