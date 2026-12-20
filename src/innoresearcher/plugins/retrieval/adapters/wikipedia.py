"""Native Wikipedia adapter using the MediaWiki API."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from innoresearcher.plugins.retrieval.adapters.http import USER_AGENT, HttpRetrievalAdapter
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry

_WIKIMEDIA_USER_AGENT = f"{USER_AGENT} (https://github.com/SawyerCooper/InnoResearcher)"


class WikipediaAdapter(HttpRetrievalAdapter):
    match_terms = (
        "definition",
        "overview",
        "encyclopedia",
        "定义",
        "概述",
        "百科",
    )
    adapter_id = "wikipedia"
    source_type = SourceType.ENCYCLOPEDIC
    content_evidence_kind = "verbatim"
    publisher = "Wikipedia"
    default_endpoint = "https://en.wikipedia.org/w/api.php"
    # MediaWiki ``extract`` is the article's own plaintext — verbatim.

    def __init__(
        self,
        *,
        language: str = "en",
        include_content: bool = True,
        **kwargs: Any,
    ) -> None:
        language = (
            language.casefold() if re.fullmatch(r"[a-z-]{2,12}", language) else "en"
        )
        endpoint = kwargs.pop("endpoint", None)
        super().__init__(
            endpoint=endpoint or f"https://{language}.wikipedia.org/w/api.php",
            **kwargs,
        )
        self.language = language
        self.include_content = include_content

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        response = self._request(
            "GET",
            headers={"User-Agent": _WIKIMEDIA_USER_AGENT},
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": request.query,
                "gsrlimit": min(request.limit, 50),
                "prop": "extracts|info",
                "exintro": 0 if self.include_content else 1,
                "explaintext": 1,
                "inprop": "url",
                "format": "json",
                "formatversion": 2,
            },
        )
        pages = (response.json().get("query") or {}).get("pages") or []
        if isinstance(pages, dict):
            pages = list(pages.values())
        items: list[RetrievalItem] = []
        for page in sorted(pages, key=lambda value: value.get("index", 0)):
            title = page.get("title") or ""
            content = page.get("extract") or ""
            url = page.get("fullurl") or (
                f"https://{self.language}.wikipedia.org/wiki/"
                f"{quote(title.replace(' ', '_'))}"
            )
            items.append(
                self._item(
                    request,
                    title=title,
                    url=url,
                    content=content if self.include_content else "",
                    external_id=page.get("pageid") or title,
                    metadata={"language": self.language},
                )
            )
        return items


def register_wikipedia_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    del settings
    registry.register(
        RetrievalCapabilities(
            adapter_id="wikipedia",
            purpose="Encyclopedic background: definitions, historical context, entity summaries via the MediaWiki API.",
            boundary="Tertiary/encyclopedic source only — not primary research, not current news, not raw numeric data.",
            best_for=[
                "what is X",
                "historical/biographical background",
                "definitions of a term or concept",
            ],
            not_for=[
                "primary research findings",
                "time-series or numeric datasets",
                "breaking news",
            ],
            cost_tier="free",
        ),
        lambda: WikipediaAdapter(),
    )
    return registry


__all__ = ["WikipediaAdapter", "register_wikipedia_adapter"]
