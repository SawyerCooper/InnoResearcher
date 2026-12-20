"""Native adapter interface for the retrieval kernel."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from innoresearcher.plugins.retrieval.async_bridge import run_sync
from innoresearcher.plugins.retrieval.models import RetrievalRequest, RetrievalResult


class BaseRetrievalAdapter(ABC):
    """Adapters implement sync retrieval; async defaults to a worker thread."""

    match_terms: tuple[str, ...] = ()

    def can_handle(
        self,
        search_check: dict[str, Any],
        search_query: dict[str, Any],
    ) -> float:
        """Return this adapter's confidence for a Check/Query pair.

        The default is deliberately conservative. Concrete adapters opt in by
        declaring ``match_terms`` or overriding this method. Search core only
        sorts these scores; it does not know domain-specific task types.
        """
        if not self.match_terms:
            return 0.0
        text = " ".join(
            [
                str(search_check.get("question") or ""),
                " ".join(
                    str(value)
                    for value in (row["statement"] for row in search_check.get("evidence_conditions", []))
                ),
                str(search_query.get("text") or ""),
            ]
        ).casefold()
        matches = sum(1 for term in self.match_terms if term.casefold() in text)
        if not matches:
            return 0.0
        return min(0.6 + 0.1 * matches, 0.95)

    @abstractmethod
    def retrieve(self, request: RetrievalRequest) -> RetrievalResult:
        """Retrieve evidence for one request."""

    async def retrieve_async(self, request: RetrievalRequest) -> RetrievalResult:
        """Retrieve without blocking the event loop."""
        return await run_sync(self.retrieve, request)

    def validate(
        self,
        retrieval_result: RetrievalResult,
        search_check: dict[str, Any],
    ) -> list[str]:
        """Return concrete validation problems; an empty list accepts evidence."""
        del search_check
        if retrieval_result.success:
            return []
        problems = [str(error).strip() for error in retrieval_result.errors if str(error).strip()]
        return problems or ["adapter returned no usable evidence"]

    def close(self) -> None:  # noqa: B027
        """Release adapter-owned resources (optional override)."""


__all__ = ["BaseRetrievalAdapter"]
