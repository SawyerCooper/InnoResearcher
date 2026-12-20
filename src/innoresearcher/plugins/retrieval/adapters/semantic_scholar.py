"""Native Semantic Scholar academic search adapter."""

from __future__ import annotations

import os
from typing import Any

from innoresearcher.plugins.retrieval.adapters.http import HttpRetrievalAdapter
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry


class SemanticScholarAdapter(HttpRetrievalAdapter):
    match_terms = (
        "paper",
        "papers",
        "study",
        "studies",
        "research",
        "citation",
        "论文",
        "研究",
        "文献",
        "引用",
    )
    adapter_id = "semantic_scholar"
    source_type = SourceType.ACADEMIC
    publisher = "Semantic Scholar"
    default_endpoint = "https://api.semanticscholar.org/graph/v1/paper/search"

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        response = self._request(
            "GET",
            self.default_endpoint,
            headers=headers,
            params={
                "query": request.query,
                "limit": min(request.limit, 100),
                "fields": (
                    "paperId,url,title,abstract,year,authors,venue,citationCount,"
                    "externalIds,openAccessPdf,tldr"
                ),
            },
        )
        # The two snippet sources carry different privileges: the authors'
        # abstract is verbatim, the S2 TLDR is a model digest (derived).
        items: list[RetrievalItem] = []
        for row in response.json().get("data") or []:
            abstract = str(row.get("abstract") or "")
            tldr = str((row.get("tldr") or {}).get("text") or "")
            snippet = (abstract or tldr)[:1000]
            items.append(
                self._item(
                    request,
                    title=str(row.get("title") or ""),
                    url=str(row.get("url") or ""),
                    content=snippet,
                    content_evidence_kind="verbatim" if abstract else "derived",
                    external_id=str(row.get("paperId") or ""),
                    metadata={
                        "year": row.get("year"),
                        "authors": [a.get("name") for a in row.get("authors") or []],
                        "venue": row.get("venue"),
                        "citations": row.get("citationCount"),
                        "external_ids": row.get("externalIds") or {},
                        "pdf_url": (row.get("openAccessPdf") or {}).get("url"),
                    },
                )
            )
        return items


def register_semantic_scholar_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    values = settings or {}
    api_key = str(
        values.get("semantic_scholar_api_key")
        or os.environ.get("SEMANTIC_SCHOLAR_API_KEY")
        or ""
    )
    registry.register(
        RetrievalCapabilities(
            adapter_id="semantic_scholar",
            purpose="Academic literature search across all fields via Semantic Scholar (papers, citations, abstracts).",
            boundary="Returns paper metadata/abstracts, not always full text; citation graph, not primary data extraction.",
            best_for=[
                "peer-reviewed methodology, prior findings, citation context, literature review claims"
            ],
            not_for=["raw datasets", "non-academic current events"],
            cost_tier="free",
        ),
        lambda: SemanticScholarAdapter(api_key=api_key),
    )
    return registry


__all__ = ["SemanticScholarAdapter", "register_semantic_scholar_adapter"]
