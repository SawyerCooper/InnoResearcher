"""Tests for retrieval registry, ReplayCache, URL exclusions, and ResearchToolkit."""

from __future__ import annotations

from pathlib import Path

from innoresearcher.config import RetrievalConfig
from innoresearcher.core.sources.registry import SourceRegistryStore
from innoresearcher.plugins.retrieval.bootstrap import build_registry_from_config
from innoresearcher.plugins.retrieval.cache import ReplayCache
from innoresearcher.plugins.retrieval.fetcher import WebFetcher
from innoresearcher.plugins.retrieval.manager import RetrievalManager
from innoresearcher.plugins.retrieval.models import RetrievalItem, RetrievalRequest, RetrievalResult
from innoresearcher.plugins.retrieval.toolkit import ResearchToolkit


class _StubOfflineRetriever:
    async def retrieve(self, request: RetrievalRequest, *, adapter_id: str) -> RetrievalResult:
        return RetrievalResult(
            request_id=request.request_id,
            success=True,
            items=[
                RetrievalItem(
                    title="Allowed Study",
                    url="https://research.example.org/paper-1",
                    content="Primary empirical evidence with quantitative findings.",
                ),
                RetrievalItem(
                    title="Excluded Domain",
                    url="https://blocked.example.com/page",
                    content="Should be filtered by excluded_url_patterns.",
                ),
            ],
            metadata={"adapter_id": adapter_id},
        )


def test_default_registry_contains_public_adapters_only() -> None:
    reg = build_registry_from_config(RetrievalConfig(), env={})
    ids = {cap.adapter_id for cap in reg.list_capabilities(available_only=False)}
    assert ids == {
        "ddg",
        "exa",
        "finance",
        "github",
        "nasa_ads",
        "openlibrary",
        "pubchem",
        "pubmed",
        "semantic_scholar",
        "stackexchange",
        "wayback",
        "wikipedia",
        "zenodo",
    }


async def test_replay_cache_and_toolkit_url_exclusion(tmp_path: Path) -> None:
    cache = ReplayCache(tmp_path / "replay.sqlite", mode="read_write")
    req = RetrievalRequest(query="battery storage 2025", limit=4)
    sample_res = RetrievalResult(
        request_id=req.request_id,
        success=True,
        items=[RetrievalItem(title="Cached Doc", url="https://example.org/a", content="text")],
    )
    cache.put("exa", req, sample_res)
    hit = cache.get("exa", req)
    assert hit is not None and hit.metadata.get("cache_hit") is True

    cfg = RetrievalConfig(excluded_url_patterns=[r"blocked\.example\.com"])
    mgr = RetrievalManager(
        cfg,
        offline_retriever=_StubOfflineRetriever(),
        cache=cache,
    )
    registry_store = SourceRegistryStore(tmp_path)
    toolkit = ResearchToolkit(
        retrieval_manager=mgr,
        fetcher=WebFetcher(strategy="none"),
        registry_store=registry_store,
        raw_dir=tmp_path / "raw",
    )
    sources = await toolkit.search("test query", adapters=["web"], limit=4)
    assert len(sources) == 1
    assert sources[0].url == "https://research.example.org/paper-1"
    assert sources[0].source_id in registry_store.to_citation_registry()
