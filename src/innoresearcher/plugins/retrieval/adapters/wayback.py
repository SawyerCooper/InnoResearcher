"""Native Internet Archive Wayback Machine adapter."""

from __future__ import annotations

from typing import Any

from innoresearcher.plugins.retrieval.adapters.http import HttpRetrievalAdapter
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry


class WaybackAdapter(HttpRetrievalAdapter):
    match_terms = (
        "wayback",
        "archived page",
        "website archive",
        "historical webpage",
        "网页存档",
        "历史网页",
        "网站快照",
    )
    adapter_id = "wayback"
    source_type = SourceType.ARCHIVE
    publisher = "Internet Archive"
    default_endpoint = "https://web.archive.org/cdx/search/cdx"
    # snippet is an adapter-composed snapshot label.

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        target = request.query.strip()
        if " " in target and not target.startswith(("http://", "https://")):
            return []
        response = self._request(
            "GET",
            self.default_endpoint,
            params={
                "url": target,
                "output": "json",
                "fl": "timestamp,original,statuscode,digest",
                "filter": "statuscode:200",
                "collapse": "digest",
                "limit": request.limit,
            },
        )
        rows = response.json()
        data_rows = rows[1:] if rows and isinstance(rows[0], list) else rows
        return [
            self._item(
                request,
                title=f"Archived snapshot {row[0]}",
                url=f"https://web.archive.org/web/{row[0]}/{row[1]}",
                content=f"Snapshot of {row[1]} at {row[0]}",
                external_id=f"wayback:{row[0]}:{row[3] if len(row) > 3 else ''}",
                metadata={"timestamp": row[0], "original_url": row[1]},
            )
            for row in data_rows
            if isinstance(row, list) and len(row) >= 2
        ]


def register_wayback_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    del settings
    registry.register(
        RetrievalCapabilities(
            adapter_id="wayback",
            purpose="Historical snapshot retrieval for a specific URL via the Internet Archive Wayback Machine.",
            boundary="Requires a specific URL to snapshot; not a search engine over arbitrary topics.",
            best_for=[
                "recovering the historical content of a page that has since changed or gone offline"
            ],
            not_for=["discovering new sources on a topic"],
            cost_tier="free",
        ),
        lambda: WaybackAdapter(),
    )
    return registry


__all__ = ["WaybackAdapter", "register_wayback_adapter"]
