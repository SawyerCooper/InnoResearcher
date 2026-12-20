"""Direct EXA retrieval adapter powered by config-injected ``ExaClient``."""

from __future__ import annotations

from typing import Any

from innoresearcher.config import RetrievalConfig
from innoresearcher.core.sources.identity import SourceIdentity as DomainSourceIdentity
from innoresearcher.plugins.retrieval.adapters.base import BaseRetrievalAdapter
from innoresearcher.plugins.retrieval.exa_client import ExaClient, resolve_exa_api_key
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    RetrievalResult,
    SourceIdentity,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry


def _extract_item_content(raw: dict[str, Any], content_mode: str) -> tuple[str, str]:
    """Return ``(content, evidence_kind)`` from one raw EXA result object."""
    text = str(raw.get("text") or "").strip()
    if text:
        return text, "verbatim"
    highlights = raw.get("highlights")
    if isinstance(highlights, list):
        joined = "\n\n".join(str(h).strip() for h in highlights if str(h).strip())
        if joined:
            return joined, "verbatim"
    summary = str(raw.get("summary") or "").strip()
    if summary:
        return summary, "derived"
    snippet = str(raw.get("content") or "").strip()
    if snippet:
        return snippet, "derived" if content_mode == "summary" else "verbatim"
    return "", "unknown"


class ExaAdapter(BaseRetrievalAdapter):
    """Broad-web Exa search adapter with optional bounded full-text upgrade."""

    adapter_id = "exa"
    source_type = SourceType.PRIMARY_WEB

    def __init__(
        self,
        *,
        config: RetrievalConfig | None = None,
        client: ExaClient | None = None,
        api_key: str = "",
        env: dict[str, str] | None = None,
    ) -> None:
        self.config = config or RetrievalConfig()
        self.client = client or ExaClient(self.config, api_key=api_key, env=env)

    def retrieve(self, request: RetrievalRequest) -> RetrievalResult:
        meta = request.metadata
        mode = request.content_mode if request.content_mode != "native" else "highlights"
        effective_mode = mode if mode in {"summary", "highlights", "text"} else "highlights"

        search_outcome = self.client.search(
            request.query,
            num_results=request.limit,
            content_mode=effective_mode,
            start_published_date=meta.get("start_published_date"),
            end_published_date=meta.get("end_published_date"),
            include_domains=meta.get("include_domains"),
            exclude_domains=meta.get("exclude_domains"),
            category=meta.get("category"),
            search_type=meta.get("search_type"),
            max_characters=meta.get("max_characters"),
            timeout_seconds=request.timeout_seconds,
        )
        if isinstance(search_outcome, str):
            return RetrievalResult(
                request_id=request.request_id,
                items=[],
                success=False,
                errors=[search_outcome],
            )

        raw_results, request_payload = search_outcome
        full_text_limit = int(meta.get("full_text_limit") or 0)
        full_text_map: dict[str, str] = {}
        if full_text_limit > 0 and effective_mode != "text":
            top_urls = [
                str(r.get("url") or "").strip()
                for r in raw_results[:full_text_limit]
                if str(r.get("url") or "").strip()
            ]
            if top_urls:
                fetched = self.client.fetch_contents(
                    top_urls,
                    max_characters=meta.get("max_characters"),
                    timeout_seconds=request.timeout_seconds,
                )
                if isinstance(fetched, dict):
                    full_text_map = fetched

        items: list[RetrievalItem] = []
        for rank, raw in enumerate(raw_results, start=1):
            url = str(raw.get("url") or "").strip()
            title = str(raw.get("title") or "").strip()
            author = raw.get("author")
            identity = DomainSourceIdentity.from_url_title(
                url=url,
                title=title,
                authors=author if isinstance(author, (str, list, tuple)) else None,
            )
            if url in full_text_map:
                content = full_text_map[url]
                ev_kind = "verbatim"
            else:
                content, ev_kind = _extract_item_content(raw, effective_mode)
            score = raw.get("score")
            items.append(
                RetrievalItem(
                    title=title,
                    url=url,
                    content=content,
                    content_evidence_kind=ev_kind,
                    source_type=self.source_type,
                    evidence_types=[self.source_type],
                    source_identity=SourceIdentity(
                        url=url,
                        title=title,
                        normalized_url=identity.normalized_url,
                        domain=identity.domain,
                        publisher=identity.domain,
                        external_id=(
                            f"exa:{identity.source_family_id}"
                            if identity.source_family_id
                            else ""
                        ),
                        source_type=self.source_type,
                    ),
                    score=float(score) if isinstance(score, (int, float)) else (1.0 / rank),
                    metadata={
                        "adapter_id": self.adapter_id,
                        "doi": identity.doi,
                        "authors": list(identity.authors),
                        "source_family_id": identity.source_family_id,
                        "published_at": str(raw.get("publishedDate") or ""),
                    },
                )
            )

        return RetrievalResult(
            request_id=request.request_id,
            items=items,
            success=True,
            errors=[],
            metadata={
                "adapter_id": self.adapter_id,
                "candidate_count": len(raw_results),
                "full_text_count": len(full_text_map),
                "request_payload": request_payload,
            },
        )


def register_exa_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    """Register the broad-web Exa adapter with explicit config/env wiring."""
    cfg_map = settings or {}
    retrieval_cfg = cfg_map.get("_retrieval_config")
    env_map = cfg_map.get("_env")
    explicit_key = str(cfg_map.get("exa_api_key") or "").strip()

    def _is_available() -> tuple[bool, str]:
        if explicit_key:
            return True, ""
        key = resolve_exa_api_key(
            retrieval_cfg if isinstance(retrieval_cfg, RetrievalConfig) else None,
            env_map if isinstance(env_map, dict) else None,
        )
        if key:
            return True, ""
        return False, "EXA API key not configured"

    registry.register(
        RetrievalCapabilities(
            adapter_id=ExaAdapter.adapter_id,
            content_modes=["summary", "highlights", "text"],
            cost_tier="metered",
            purpose=(
                "General web search with original excerpts and optional full-text reading "
                "for explanatory, current, or narrative web sources outside specialist databases."
            ),
            boundary=(
                "Broad-web primary search backend (also accessible via the provider-neutral "
                "'web' alias in RetrievalManager)."
            ),
            best_for=[
                "explanatory, methodological, or current web content outside specialist boundaries",
                "industry reports, documentation, official announcements, and news",
            ],
            not_for=[
                "queries already better served by a registered specialist database"
            ],
        ),
        lambda: ExaAdapter(
            config=retrieval_cfg if isinstance(retrieval_cfg, RetrievalConfig) else None,
            api_key=explicit_key,
            env=env_map if isinstance(env_map, dict) else None,
        ),
        availability_check=_is_available,
    )
    return registry


__all__ = ["ExaAdapter", "register_exa_adapter"]
