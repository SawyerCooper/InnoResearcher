"""Native Open Library book search adapter."""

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


class OpenLibraryAdapter(HttpRetrievalAdapter):
    match_terms = (
        "isbn",
        "book edition",
        "publication edition",
        "openlibrary",
        "书籍版本",
        "出版版本",
        "图书",
    )
    adapter_id = "openlibrary"
    source_type = SourceType.BOOK
    publisher = "Open Library"
    default_endpoint = "https://openlibrary.org/search.json"
    # snippet is an adapter-joined author-name string — composed, derived.

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        response = self._request(
            "GET",
            self.default_endpoint,
            params={"q": request.query, "limit": min(request.limit, 100)},
        )
        return [
            self._item(
                request,
                title=str(row.get("title") or ""),
                url=f"https://openlibrary.org{row.get('key') or ''}",
                content=", ".join(row.get("author_name") or []),
                external_id=str(row.get("key") or ""),
                metadata={
                    "authors": row.get("author_name") or [],
                    "first_publish_year": row.get("first_publish_year"),
                    "isbn": (row.get("isbn") or [])[:5],
                },
            )
            for row in response.json().get("docs") or []
        ]


def register_openlibrary_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    del settings
    registry.register(
        RetrievalCapabilities(
            adapter_id="openlibrary",
            purpose="Book metadata and bibliographic search.",
            boundary="Metadata only (title/author/edition/availability) — not full book text.",
            best_for=["identifying an edition or bibliographic reference for a book"],
            not_for=["book content, quotes, or full text"],
            cost_tier="free",
        ),
        lambda: OpenLibraryAdapter(),
    )
    return registry


__all__ = ["OpenLibraryAdapter", "register_openlibrary_adapter"]
