"""Native Zenodo research dataset adapter."""

from __future__ import annotations

from typing import Any

from innoresearcher.plugins.retrieval.adapters.http import HttpRetrievalAdapter, clean_html
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry


class ZenodoAdapter(HttpRetrievalAdapter):
    # Deliberately narrow: "dataset"/"research data"/"data repository" (and
    # their Chinese equivalents) are generic boilerplate that shows up in
    # almost any SearchCheck's acceptance wording, not a signal that Zenodo
    # specifically is the right source. base.can_handle awards >= 0.6 on a
    # single match, so a broad term here made Zenodo win a specialist slot
    # for unrelated (e.g. finance) queries and return mostly irrelevant
    # papers. Keep only terms that name Zenodo itself.
    match_terms = ("zenodo", "zenodo.org")
    adapter_id = "zenodo"
    source_type = SourceType.DATASET
    content_evidence_kind = "verbatim"
    publisher = "Zenodo"
    default_endpoint = "https://zenodo.org/api/records"
    # snippet is the record description authored by the uploader.

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        response = self._request(
            "GET",
            self.default_endpoint,
            params={
                "q": request.query,
                "size": min(request.limit, 100),
                "sort": "bestmatch",
            },
        )
        hits = (response.json().get("hits") or {}).get("hits") or []
        return [
            self._item(
                request,
                title=str((row.get("metadata") or {}).get("title") or ""),
                # Zenodo's current records API exposes the public record page
                # as ``self_html``.  ``html`` is retained as a compatibility
                # fallback for older payloads; the deterministic record URL
                # keeps otherwise valid accession-only results citable.
                url=str(
                    (row.get("links") or {}).get("self_html")
                    or (row.get("links") or {}).get("html")
                    or (
                        f"https://zenodo.org/records/{row.get('id')}"
                        if row.get("id") is not None
                        else ""
                    )
                ),
                content=clean_html((row.get("metadata") or {}).get("description"))[
                    :1000
                ],
                external_id=f"zenodo:{row.get('id')}",
                metadata={
                    "doi": (row.get("metadata") or {}).get("doi"),
                    "resource_type": (row.get("metadata") or {}).get("resource_type"),
                    "published_at": (row.get("metadata") or {}).get("publication_date"),
                },
            )
            for row in hits
        ]


def register_zenodo_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    del settings
    registry.register(
        RetrievalCapabilities(
            adapter_id="zenodo",
            purpose="Research dataset and output repository search (archived datasets, supplementary research materials).",
            boundary="Indexes deposited research artifacts, not a general document or paper search engine.",
            best_for=[
                "locating an archived dataset or research output tied to a study"
            ],
            not_for=[
                "general literature search (use semantic_scholar/pubmed/nasa_ads)"
            ],
            cost_tier="free",
        ),
        lambda: ZenodoAdapter(),
    )
    return registry


__all__ = ["ZenodoAdapter", "register_zenodo_adapter"]
