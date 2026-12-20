"""Native PubMed biomedical literature adapter."""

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


class PubMedAdapter(HttpRetrievalAdapter):
    match_terms = (
        "clinical",
        "biomedical",
        "medical",
        "medicine",
        "patient",
        "disease",
        "医学",
        "临床",
        "患者",
        "疾病",
        "疗效",
    )
    adapter_id = "pubmed"
    source_type = SourceType.BIOMEDICAL
    publisher = "PubMed"
    default_endpoint = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    # snippet is an adapter-composed citation string, not the abstract.

    def _params(self, values: dict[str, Any]) -> dict[str, Any]:
        return {**values, **({"api_key": self.api_key} if self.api_key else {})}

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        base = self.default_endpoint
        search = self._request(
            "GET",
            f"{base}/esearch.fcgi",
            params=self._params(
                {
                    "db": "pubmed",
                    "term": request.query,
                    "retmode": "json",
                    "retmax": min(request.limit, 100),
                    "sort": "relevance",
                }
            ),
        ).json()
        pmids = [
            str(value)
            for value in (search.get("esearchresult") or {}).get("idlist") or []
        ]
        if not pmids:
            return []
        summary = (
            self._request(
                "GET",
                f"{base}/esummary.fcgi",
                params=self._params(
                    {"db": "pubmed", "id": ",".join(pmids), "retmode": "json"}
                ),
            )
            .json()
            .get("result")
            or {}
        )
        items: list[RetrievalItem] = []
        for pmid in pmids:
            entry = summary.get(pmid)
            if not isinstance(entry, dict):
                continue
            article_ids = {
                str(aid.get("idtype") or "").casefold(): str(aid.get("value") or "")
                for aid in entry.get("articleids") or []
                if isinstance(aid, dict)
            }
            items.append(
                self._item(
                    request,
                    title=str(entry.get("title") or ""),
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    content=str(entry.get("source") or "PubMed article"),
                    external_id=f"pmid:{pmid}",
                    metadata={
                        "authors": [
                            author.get("name")
                            for author in entry.get("authors") or []
                            if isinstance(author, dict)
                        ],
                        "published_at": entry.get("pubdate"),
                        "journal": entry.get("fulljournalname"),
                        "pmc_id": article_ids.get("pmc", ""),
                        "doi": article_ids.get("doi", ""),
                    },
                )
            )
        return items


def register_pubmed_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    values = settings or {}
    api_key = str(values.get("pubmed_api_key") or os.environ.get("NCBI_API_KEY") or "")
    registry.register(
        RetrievalCapabilities(
            adapter_id="pubmed",
            purpose="Biomedical and life-sciences literature search (clinical, medical, biological research).",
            boundary="Biomedical/life-sciences scope only; not a general academic search engine.",
            best_for=[
                "clinical studies",
                "biomedical mechanisms",
                "medical literature claims",
            ],
            not_for=["non-biomedical academic fields", "general web content"],
            cost_tier="free",
        ),
        lambda: PubMedAdapter(api_key=api_key),
    )
    return registry


__all__ = ["PubMedAdapter", "register_pubmed_adapter"]
