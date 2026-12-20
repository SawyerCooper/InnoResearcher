"""Native GitHub repository search adapter."""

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


class GitHubAdapter(HttpRetrievalAdapter):
    match_terms = (
        "github",
        "repository",
        "source code",
        "open source",
        "commit",
        "代码仓库",
        "开源",
        "源码",
    )
    adapter_id = "github"
    source_type = SourceType.CODE
    content_evidence_kind = "verbatim"
    publisher = "GitHub"
    default_endpoint = "https://api.github.com/search/repositories"
    # snippet is the repository owner's own description — verbatim.

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        headers = {
            "Accept": "application/vnd.github+json",
            **({"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}),
        }
        response = self._request(
            "GET",
            self.default_endpoint,
            headers=headers,
            params={
                "q": request.query,
                "per_page": min(request.limit, 100),
                "sort": "stars",
                "order": "desc",
            },
        )
        return [
            self._item(
                request,
                title=str(row.get("full_name") or row.get("name") or ""),
                url=str(row.get("html_url") or ""),
                content=str(row.get("description") or ""),
                external_id=f"github:{row.get('id')}",
                metadata={
                    "owner": (row.get("owner") or {}).get("login"),
                    "stars": row.get("stargazers_count"),
                    "forks": row.get("forks_count"),
                    "language": row.get("language"),
                    "topics": row.get("topics") or [],
                },
            )
            for row in response.json().get("items") or []
        ]


def register_github_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    values = settings or {}
    api_key = str(
        values.get("github_api_key") or os.environ.get("GITHUB_API_KEY") or ""
    )
    registry.register(
        RetrievalCapabilities(
            adapter_id="github",
            purpose="Source-code and repository search (implementations, issues, project metadata).",
            boundary="Code and repository content only — not general documentation or prose explanations.",
            best_for=[
                "how is X implemented",
                "existence/popularity of a codebase or library",
                "code-level technical detail",
            ],
            not_for=["narrative or conceptual explanations not tied to a codebase"],
            cost_tier="free",
        ),
        lambda: GitHubAdapter(api_key=api_key),
    )
    return registry


__all__ = ["GitHubAdapter", "register_github_adapter"]
