"""Config-injected EXA HTTP client with retries, 402 billing isolation, and circuit breaker."""

from __future__ import annotations

import logging
import os
import ssl
import time
from typing import Any

import httpx

from innoresearcher.config import RetrievalConfig, resolve_secret_env
from innoresearcher.plugins.retrieval.circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)

_EXA_SEARCH_ENDPOINT = "https://api.exa.ai/search"
_EXA_CONTENTS_ENDPOINT = "https://api.exa.ai/contents"
_VALID_SEARCH_TYPES = frozenset(
    {"instant", "fast", "auto", "deep-lite", "deep", "deep-reasoning"}
)


def _clean_list(values: tuple[str, ...] | list[str] | None) -> list[str]:
    return [str(v).strip() for v in (values or []) if v is not None and str(v).strip()]


def _normalize_search_type(value: str | None) -> str:
    candidate = str(value or "auto").strip().lower()
    return candidate if candidate in _VALID_SEARCH_TYPES else "auto"


def _clip_text(value: Any, max_chars: int = 12000) -> str:
    text = str(value or "").strip()
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 20)].rstrip() + "\n…[truncated]…"


def resolve_exa_api_key(
    config: RetrievalConfig | None = None,
    env: dict[str, str] | None = None,
) -> str:
    """Resolve EXA API key from configured env var, falling back to EXA_API_KEY1 / EXA_API_KEY."""
    candidates: list[str] = []
    if config is not None and config.exa_api_key_env:
        candidates.append(config.exa_api_key_env)
    for fallback in ("EXA_API_KEY1", "EXA_API_KEY"):
        if fallback not in candidates:
            candidates.append(fallback)
    for var_name in candidates:
        key = resolve_secret_env(var_name, env)
        if key:
            return key
    return ""


class ExaClient:
    """Explicitly configured EXA client (no global config singletons)."""

    def __init__(
        self,
        config: RetrievalConfig | None = None,
        *,
        api_key: str = "",
        env: dict[str, str] | None = None,
        retry_base_delay: float = 1.0,
        circuit_breaker: CircuitBreaker | None = None,
    ) -> None:
        self.config = config or RetrievalConfig()
        self._env = dict(env) if env is not None else None
        self._explicit_api_key = api_key.strip()
        self._retry_base_delay = max(0.05, float(retry_base_delay))
        self.circuit = circuit_breaker or CircuitBreaker(
            name="exa",
            failure_threshold=self.config.exa_circuit_failure_threshold,
            recovery_timeout=60.0,
        )

    def api_key(self) -> str:
        if self._explicit_api_key:
            return self._explicit_api_key
        env_map = self._env if self._env is not None else dict(os.environ)
        return resolve_exa_api_key(self.config, env_map)

    def _headers(self, key: str) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "x-api-key": key,
            "x-exa-integration": "innoresearcher-http",
        }

    def _post_json(
        self,
        endpoint: str,
        payload: dict[str, Any],
        *,
        query_label: str,
        deadline: float | None = None,
    ) -> dict[str, Any] | str:
        if not self.circuit.can_execute():
            return "[ERROR] EXA service temporarily unavailable (circuit breaker open)."
        key = self.api_key()
        if not key:
            return (
                f"[ERROR] No EXA API key configured. Set {self.config.exa_api_key_env} "
                "or EXA_API_KEY1."
            )

        operation = endpoint.rsplit("/", 1)[-1]
        max_retries = self.config.exa_max_retries
        http_timeout = self.config.exa_http_timeout

        for attempt in range(max_retries + 1):
            remaining = None if deadline is None else deadline - time.monotonic()
            if remaining is not None and remaining <= 0:
                return "[ERROR] EXA evidence deadline reached."
            timeout = http_timeout if remaining is None else min(http_timeout, remaining)

            with httpx.Client(timeout=timeout) as client:
                try:
                    resp = client.post(endpoint, json=payload, headers=self._headers(key))
                    if resp.status_code == 402:
                        # Billing state, not service outage — never trip circuit breaker.
                        logger.error(
                            "EXA key out of credits (402) for query=%r", query_label[:40]
                        )
                        return (
                            "[ERROR] EXA API key out of credits (402 Payment Required). "
                            "Top up your Exa account or update the API key."
                        )
                    if resp.status_code == 429:
                        if attempt < max_retries:
                            delay = self._retry_base_delay * (2**attempt)
                            if deadline is not None and time.monotonic() + delay >= deadline:
                                return "[ERROR] EXA evidence deadline reached."
                            time.sleep(delay)
                            continue
                        self.circuit.record_failure()
                        return "[ERROR] EXA API rate-limited after retries."
                    resp.raise_for_status()
                    self.circuit.record_success()
                    data = resp.json()
                    return data if isinstance(data, dict) else {}
                except httpx.TimeoutException:
                    if attempt < max_retries:
                        delay = self._retry_base_delay * (2**attempt)
                        if deadline is not None and time.monotonic() + delay >= deadline:
                            return "[ERROR] EXA evidence deadline reached."
                        time.sleep(delay)
                        continue
                    self.circuit.record_failure()
                    return (
                        f"[ERROR] EXA {operation} timed out after {max_retries + 1} attempts."
                    )
                except (httpx.NetworkError, httpx.RemoteProtocolError, ssl.SSLEOFError) as exc:
                    cause: BaseException | None = exc
                    certificate_error = False
                    seen: set[int] = set()
                    while cause is not None and id(cause) not in seen:
                        seen.add(id(cause))
                        if isinstance(cause, ssl.SSLCertVerificationError) or (
                            "CERTIFICATE_VERIFY_FAILED" in str(cause)
                        ):
                            certificate_error = True
                            break
                        cause = cause.__cause__ or cause.__context__
                    if not certificate_error and attempt < max_retries:
                        delay = self._retry_base_delay * (2**attempt)
                        if deadline is not None and time.monotonic() + delay >= deadline:
                            return "[ERROR] EXA evidence deadline reached."
                        logger.warning(
                            "EXA %s transport error (%s) attempt %d/%d; retrying in %.1fs",
                            operation,
                            type(exc).__name__,
                            attempt + 1,
                            max_retries + 1,
                            delay,
                        )
                        time.sleep(delay)
                        continue
                    self.circuit.record_failure()
                    return f"[ERROR] EXA {operation} failed after {attempt + 1} attempts: {exc}"
                except Exception as exc:
                    self.circuit.record_failure()
                    return f"[ERROR] EXA {operation} failed: {exc}"

        self.circuit.record_failure()
        return "[ERROR] EXA search exhausted retries."

    def build_search_payload(
        self,
        query: str,
        num_results: int,
        *,
        content_mode: str = "highlights",
        start_published_date: str | None = None,
        end_published_date: str | None = None,
        include_domains: tuple[str, ...] | list[str] | None = None,
        exclude_domains: tuple[str, ...] | list[str] | None = None,
        category: str | None = None,
        search_type: str | None = None,
        max_characters: int | None = None,
    ) -> dict[str, Any]:
        mode = content_mode if content_mode in {"summary", "highlights", "text"} else "highlights"
        if mode == "text":
            contents: dict[str, Any] = {
                "text": {"maxCharacters": max_characters or self.config.exa_text_max_characters}
            }
        else:
            contents = {mode: True}
        payload: dict[str, Any] = {
            "query": query,
            "numResults": max(1, int(num_results)),
            "type": _normalize_search_type(search_type),
            "contents": contents,
        }
        category_clean = (category or "").strip()
        if category_clean:
            payload["category"] = category_clean
        supports_native_filters = category_clean not in {"company", "people"}
        if start_published_date and supports_native_filters:
            payload["startPublishedDate"] = start_published_date
        if end_published_date and supports_native_filters:
            payload["endPublishedDate"] = end_published_date
        inc = _clean_list(include_domains)
        if inc:
            payload["includeDomains"] = inc
        exc = _clean_list(exclude_domains)
        if exc and supports_native_filters:
            payload["excludeDomains"] = exc
        return payload

    def search(
        self,
        query: str,
        *,
        num_results: int | None = None,
        content_mode: str = "highlights",
        start_published_date: str | None = None,
        end_published_date: str | None = None,
        include_domains: tuple[str, ...] | list[str] | None = None,
        exclude_domains: tuple[str, ...] | list[str] | None = None,
        category: str | None = None,
        search_type: str | None = None,
        max_characters: int | None = None,
        timeout_seconds: float | None = None,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]] | str:
        """Execute an EXA search and return ``(results, request_payload)`` or error string."""
        limit = num_results if num_results is not None else self.config.exa_candidate_limit
        payload = self.build_search_payload(
            query,
            limit,
            content_mode=content_mode,
            start_published_date=start_published_date,
            end_published_date=end_published_date,
            include_domains=include_domains,
            exclude_domains=exclude_domains,
            category=category,
            search_type=search_type,
            max_characters=max_characters,
        )
        deadline = (
            time.monotonic() + float(timeout_seconds)
            if timeout_seconds is not None and timeout_seconds > 0
            else None
        )
        data = self._post_json(
            _EXA_SEARCH_ENDPOINT, payload, query_label=query, deadline=deadline
        )
        if isinstance(data, str):
            return data
        raw_results = data.get("results", [])
        results = [item for item in raw_results if isinstance(item, dict)]
        return results, payload

    def fetch_contents(
        self,
        urls: list[str],
        *,
        max_characters: int | None = None,
        timeout_seconds: float | None = None,
    ) -> dict[str, str] | str:
        """Fetch full text for selected URLs via ``/contents``."""
        clean_urls = list(dict.fromkeys(u.strip() for u in urls if u and u.strip()))
        if not clean_urls:
            return {}
        char_cap = (
            max_characters
            if max_characters is not None
            else self.config.exa_text_max_characters
        )
        payload: dict[str, Any] = {
            "urls": clean_urls,
            "text": {"maxCharacters": char_cap} if char_cap else True,
        }
        deadline = (
            time.monotonic() + float(timeout_seconds)
            if timeout_seconds is not None and timeout_seconds > 0
            else None
        )
        data = self._post_json(
            _EXA_CONTENTS_ENDPOINT, payload, query_label=clean_urls[0], deadline=deadline
        )
        if isinstance(data, str):
            return data
        extracted: dict[str, str] = {}
        for item in data.get("results", []):
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or item.get("id") or "").strip()
            text = str(item.get("text") or "").strip()
            if url and text:
                extracted[url] = _clip_text(text, char_cap) if char_cap else text
        return extracted


__all__ = [
    "ExaClient",
    "resolve_exa_api_key",
]
