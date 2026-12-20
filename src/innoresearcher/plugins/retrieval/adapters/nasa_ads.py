"""Native NASA ADS academic search adapter."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import quote

from innoresearcher.plugins.retrieval.adapters.http import HttpRetrievalAdapter
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry


class NasaAdsAdapter(HttpRetrievalAdapter):
    match_terms = (
        "astronomy",
        "astrophysics",
        "planet",
        "galaxy",
        "telescope",
        "天文",
        "天体物理",
        "行星",
        "星系",
    )
    adapter_id = "nasa_ads"
    source_type = SourceType.ACADEMIC
    content_evidence_kind = "verbatim"
    publisher = "NASA ADS"
    default_endpoint = "https://api.adsabs.harvard.edu/v1/search/query"
    # snippet is the paper's own abstract — verbatim.

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        if not self.api_key:
            raise RuntimeError("NASA ADS API key is not configured")
        response = self._request(
            "GET",
            self.default_endpoint,
            headers={"Authorization": f"Bearer {self.api_key}"},
            params={
                "q": request.query,
                "rows": min(request.limit, 100),
                "fl": "bibcode,title,abstract,author,year,doi,citation_count",
            },
        )
        docs = (response.json().get("response") or {}).get("docs") or []
        return [
            self._item(
                request,
                title=str((row.get("title") or [""])[0]),
                url=(
                    "https://ui.adsabs.harvard.edu/abs/"
                    f"{quote(str(row.get('bibcode') or ''))}/abstract"
                ),
                content=str(row.get("abstract") or "")[:1000],
                external_id=f"ads:{row.get('bibcode')}",
                metadata={
                    "authors": row.get("author") or [],
                    "year": row.get("year"),
                    "doi": row.get("doi") or [],
                    "citations": row.get("citation_count"),
                },
            )
            for row in docs
        ]


def register_nasa_ads_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    values = settings or {}
    api_key = str(
        values.get("nasa_ads_api_key") or os.environ.get("NASA_ADS_API_KEY") or ""
    )
    registry.register(
        RetrievalCapabilities(
            adapter_id="nasa_ads",
            purpose="Astronomy and astrophysics literature search via the NASA Astrophysics Data System.",
            boundary="Astronomy/astrophysics scope only.",
            best_for=[
                "astrophysics/astronomy research literature and citation context"
            ],
            not_for=["non-astronomy academic fields"],
            cost_tier="free",
        ),
        lambda: NasaAdsAdapter(api_key=api_key),
        availability_check=lambda: (
            bool(api_key),
            "" if api_key else "NASA ADS API key is not configured",
        ),
    )
    return registry


__all__ = ["NasaAdsAdapter", "register_nasa_ads_adapter"]
