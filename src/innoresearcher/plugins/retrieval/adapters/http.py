"""Typed HTTP retrieval adapter built on the composable transport."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any

import httpx

from innoresearcher.plugins.retrieval.adapters.base import BaseRetrievalAdapter
from innoresearcher.plugins.retrieval.adapters.http_security import (
    USER_AGENT,
    clean_html,
    compact_metadata,
    is_safe_public_url,
    normalize_secret,
    redact_text,
    sanitize_url,
)
from innoresearcher.plugins.retrieval.http_transport import (
    HttpTransport,
    is_retryable_transport_error,
)
from innoresearcher.plugins.retrieval.models import (
    RetrievalItem,
    RetrievalRequest,
    RetrievalResult,
    SourceIdentity,
    SourceType,
)


class HttpRetrievalAdapter(BaseRetrievalAdapter):
    """Typed adapter facade sharing a bounded, injectable HTTP transport."""

    adapter_id = ""
    source_type = SourceType.WEB
    publisher = ""
    content_evidence_kind = "unknown"
    default_endpoint = ""
    # Fail-closed evidence-privilege defaults for this adapter's snippet and
    # content fields.  Subclasses declare the truthful kinds once; undeclared
    # stays "unknown" and can never support a direct verdict downstream.

    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        transport: HttpTransport | None = None,
        api_key: str | None = None,
        endpoint: str | None = None,
        timeout: float = 20.0,
        max_retries: int = 1,
        retry_base_delay: float = 0.25,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if client is not None and transport is not None:
            raise ValueError("pass client or transport, not both")
        self.api_key = normalize_secret(api_key)
        self.endpoint = str(endpoint or self.default_endpoint).rstrip("/")
        if not is_safe_public_url(self.endpoint):
            raise ValueError(
                f"unsafe or invalid adapter endpoint: {sanitize_url(self.endpoint)}"
            )
        self.transport = transport or HttpTransport(
            client=client,
            timeout=timeout,
            max_retries=max_retries,
            retry_base_delay=retry_base_delay,
            sleep=sleep,
            context_name=self.adapter_id,
        )
        # Temporary compatibility aliases for callers/tests inspecting the client.
        self._client = self.transport.client
        self.timeout = self.transport.timeout
        self.max_retries = self.transport.max_retries
        self.retry_base_delay = self.transport.retry_base_delay

    def retrieve(self, request: RetrievalRequest) -> RetrievalResult:
        """Run provider retrieval under the request timeout and result limit."""

        try:
            with self.transport.request_scope(request.timeout_seconds):
                items = self._retrieve_items(request)[: request.limit]
            return self._typed_result(request, items)
        except httpx.HTTPError as exc:
            return self._typed_result(request, [], error=exc)

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        raise NotImplementedError("_retrieve_items is not implemented")

    def _request(
        self,
        method: str,
        url: str | None = None,
        **kwargs: Any,
    ) -> httpx.Response:
        return self.transport.request(
            method,
            str(url or self.endpoint),
            secrets=(self.api_key,),
            **kwargs,
        )

    def _item(
        self,
        request: RetrievalRequest,
        *,
        title: Any,
        url: Any,
        content: Any = "",
        content_evidence_kind: str | None = None,
        external_id: Any = "",
        source_type: SourceType | None = None,
        publisher: str | None = None,
        score: float | int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> RetrievalItem:
        item_type = source_type or self.source_type
        item_publisher = publisher or self.publisher
        safe_url = sanitize_url(url, self.api_key)
        external = str(external_id or "")
        identity_external = f"{self.adapter_id}:{external}" if external else ""
        safe_score = float(score) if isinstance(score, (int, float)) else None
        return RetrievalItem(
            title=redact_text(title, self.api_key).strip(),
            url=safe_url,
            content=redact_text(content, self.api_key).strip(),
            content_evidence_kind=content_evidence_kind or self.content_evidence_kind,
            source_type=item_type,
            evidence_types=[item_type],
            source_identity=SourceIdentity(
                url=safe_url,
                title=redact_text(title, self.api_key).strip(),
                publisher=item_publisher,
                external_id=identity_external,
                source_type=item_type,
            ),
            score=safe_score,
            metadata=compact_metadata(
                {
                    "adapter_id": self.adapter_id,
                    "publisher": item_publisher,
                    **dict(metadata or {}),
                },
                self.api_key,
            ),
        )

    def _typed_result(
        self,
        request: RetrievalRequest,
        items: list[RetrievalItem],
        *,
        error: BaseException | None = None,
    ) -> RetrievalResult:
        return RetrievalResult(
            request_id=request.request_id,
            items=items,
            success=error is None,
            retry_action="retry_same_input"
            if is_retryable_transport_error(error)
            else "stop",
            errors=[redact_text(error, self.api_key)] if error is not None else [],
        )

    def close(self) -> None:
        self.transport.close()


__all__ = [
    "HttpRetrievalAdapter",
    "USER_AGENT",
    "clean_html",
    "compact_metadata",
    "is_safe_public_url",
    "normalize_secret",
    "redact_text",
    "sanitize_url",
]
