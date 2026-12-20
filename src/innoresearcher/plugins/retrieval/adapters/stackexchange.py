"""Native Stack Exchange Q&A search adapter."""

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


class StackExchangeAdapter(HttpRetrievalAdapter):
    match_terms = (
        "stack overflow",
        "stackexchange",
        "programming question",
        "编程问题",
        "技术问答",
    )
    adapter_id = "stackexchange"
    source_type = SourceType.QNA
    content_evidence_kind = "verbatim"
    publisher = "Stack Exchange"
    default_endpoint = "https://api.stackexchange.com/2.3/search/advanced"
    # snippet is the cleaned question body — verbatim.

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        response = self._request(
            "GET",
            self.default_endpoint,
            params={
                "q": request.query,
                "site": "stackoverflow",
                "pagesize": min(request.limit, 100),
                "order": "desc",
                "sort": "relevance",
                "filter": "withbody",
            },
        )
        return [
            self._item(
                request,
                title=clean_html(row.get("title")),
                url=str(row.get("link") or ""),
                content=clean_html(row.get("body"))[:1000],
                external_id=f"stackexchange:{row.get('question_id')}",
                metadata={
                    "score": row.get("score"),
                    "answers": row.get("answer_count"),
                    "accepted": row.get("accepted_answer_id") is not None,
                    "tags": row.get("tags") or [],
                },
            )
            for row in response.json().get("items") or []
        ]


def register_stackexchange_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    del settings
    registry.register(
        RetrievalCapabilities(
            adapter_id="stackexchange",
            purpose="Q&A search across Stack Exchange sites (programming and other technical Q&A communities).",
            boundary="Community Q&A content, not authoritative documentation or primary literature.",
            best_for=[
                "practical how-to questions",
                "common technical pitfalls and community consensus",
            ],
            not_for=["authoritative claims requiring primary-source citation"],
            cost_tier="free",
        ),
        lambda: StackExchangeAdapter(),
    )
    return registry


__all__ = ["StackExchangeAdapter", "register_stackexchange_adapter"]
