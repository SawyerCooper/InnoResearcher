"""Composable bounded HTTP transport for native retrieval adapters."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

from innoresearcher.plugins.retrieval.adapters.http_security import (
    USER_AGENT,
    is_safe_public_url,
    sanitize_url,
)


def is_retryable_transport_error(error: BaseException | None) -> bool:
    """Classify typed transport failures without guessing provider error text."""
    if isinstance(error, (httpx.TransportError, TimeoutError, ConnectionError)):
        return True
    return isinstance(error, httpx.HTTPStatusError) and (
        error.response.status_code in {408, 429} or error.response.status_code >= 500
    )


class HttpTransport:
    """HTTP client ownership, request scoping, retries, and SSRF protection."""

    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        timeout: float = 20.0,
        max_retries: int = 1,
        retry_base_delay: float = 0.25,
        sleep: Callable[[float], None] = time.sleep,
        context_name: str = "retrieval",
    ) -> None:
        self.timeout = max(0.1, float(timeout))
        self.max_retries = max(0, min(int(max_retries), 3))
        self.retry_base_delay = max(0.0, float(retry_base_delay))
        self._sleep = sleep
        self._owns_client = client is None
        self.client = client or httpx.Client(
            headers={"User-Agent": USER_AGENT},
            follow_redirects=False,
        )
        self._request_timeout: ContextVar[float] = ContextVar(
            f"{context_name}_request_timeout",
            default=self.timeout,
        )

    @contextmanager
    def request_scope(self, timeout_seconds: float) -> Iterator[None]:
        """Apply one retrieval request's timeout to every provider call."""

        token = self._request_timeout.set(
            max(0.1, min(self.timeout, float(timeout_seconds)))
        )
        try:
            yield
        finally:
            self._request_timeout.reset(token)

    def request(
        self,
        method: str,
        url: str,
        *,
        secrets: tuple[str, ...] = (),
        **kwargs: Any,
    ) -> httpx.Response:
        """Send a guarded request with bounded retry/backoff semantics."""

        target = str(url)
        if not is_safe_public_url(target):
            raise ValueError(f"unsafe request target: {sanitize_url(target, *secrets)}")
        headers = {"User-Agent": USER_AGENT, **dict(kwargs.pop("headers", {}) or {})}
        timeout = kwargs.pop("timeout", self._request_timeout.get())
        for retry in range(self.max_retries + 1):
            try:
                response = self.client.request(
                    method,
                    target,
                    headers=headers,
                    timeout=timeout,
                    follow_redirects=False,
                    **kwargs,
                )
            except httpx.TimeoutException:
                if retry >= self.max_retries:
                    raise
                self._sleep(self.retry_base_delay * (2**retry))
                continue
            if response.status_code == 429 or response.status_code >= 500:
                if retry < self.max_retries:
                    self._sleep(self.retry_delay(response, retry))
                    continue
            response.raise_for_status()
            return response
        raise RuntimeError("HTTP retry loop terminated unexpectedly")

    def retry_delay(self, response: httpx.Response, retry: int) -> float:
        retry_after = response.headers.get("Retry-After", "").strip()
        if retry_after:
            try:
                return min(max(float(retry_after), 0.0), 30.0)
            except ValueError:
                try:
                    retry_at = parsedate_to_datetime(retry_after)
                    if retry_at.tzinfo is None:
                        retry_at = retry_at.replace(tzinfo=UTC)
                    return min(
                        max(
                            (retry_at - datetime.now(UTC)).total_seconds(),
                            0.0,
                        ),
                        30.0,
                    )
                except (TypeError, ValueError, OverflowError):
                    pass
        return self.retry_base_delay * (2**retry)

    def close(self) -> None:
        if self._owns_client:
            self.client.close()


__all__ = ["HttpTransport", "is_retryable_transport_error"]
