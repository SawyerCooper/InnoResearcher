"""Fail-open dual-channel web & PDF document fetcher with ReplayCache and BM25 focus."""

from __future__ import annotations

import asyncio
import io
import re
from typing import Literal

import httpx
import pdfplumber
import trafilatura
from curl_cffi import requests as curl_requests
from loguru import logger
from pydantic import BaseModel, ConfigDict
from rank_bm25 import BM25Okapi

from innoresearcher.core.logging import sanitize_log_text, summarize_error
from innoresearcher.core.sources.chunking import split_source_text
from innoresearcher.core.sources.identity import source_url_key
from innoresearcher.plugins.retrieval.adapters.http_security import USER_AGENT, is_safe_public_url
from innoresearcher.plugins.retrieval.async_bridge import run_sync
from innoresearcher.plugins.retrieval.cache import ReplayCache
from innoresearcher.plugins.retrieval.exa_client import ExaClient

FetchStrategy = Literal["local_first", "exa_first", "none"]
FetchStatus = Literal["ok", "cached", "failed", "skipped"]

_EN_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
_MAX_BODY_BYTES = 5 * 1024 * 1024
_MAX_PDF_PAGES = 20
_MIN_LOCAL_CHARS = 400


class FetchedDocument(BaseModel):
    """Normalized full-text fetch outcome."""

    model_config = ConfigDict(extra="forbid")

    url: str
    status: FetchStatus
    method: str = ""
    text: str = ""
    char_count: int = 0
    cached: bool = False
    error: str = ""


def tokenize_bilingual(text: str) -> list[str]:
    """Tokenize English words and CJK unigrams/bigrams for bilingual BM25 scoring."""
    lowered = (text or "").casefold()
    tokens = _EN_TOKEN_RE.findall(lowered)
    for run in _CJK_RUN_RE.findall(lowered):
        tokens.extend(list(run))
        tokens.extend(run[i : i + 2] for i in range(len(run) - 1))
    return tokens


def focus_extract_text(text: str, focus_query: str, max_chars: int) -> str:
    """Return a query-focused slice of long text while preserving table headers."""
    cleaned = (text or "").strip()
    if len(cleaned) <= max_chars:
        return cleaned
    if not focus_query.strip():
        return cleaned[:max_chars].rstrip() + "\n…[truncated]…"

    chunk_size = max(2_000, min(3_000, max_chars // 2))
    chunks = split_source_text(
        cleaned,
        raw_file="doc",
        block_number=1,
        max_chars=chunk_size,
        overlap_chars=min(250, chunk_size // 10),
    )
    if len(chunks) <= 1:
        return cleaned[:max_chars].rstrip() + "\n…[truncated]…"

    tokenized_docs = [tokenize_bilingual(ch.text) or ["_empty_"] for ch in chunks]
    query_tokens = tokenize_bilingual(focus_query)
    if not query_tokens:
        return cleaned[:max_chars].rstrip() + "\n…[truncated]…"

    scores = BM25Okapi(tokenized_docs).get_scores(query_tokens)
    ranked_indices = sorted(range(len(chunks)), key=lambda i: float(scores[i]), reverse=True)

    selected: list[int] = []
    budget = 0
    for idx in ranked_indices:
        chunk_len = len(chunks[idx].text)
        if selected and budget + chunk_len > max_chars:
            continue
        selected.append(idx)
        budget += chunk_len
        if budget >= max_chars:
            break

    selected.sort()
    joined = "\n\n[...]\n\n".join(chunks[i].text.strip() for i in selected)
    return joined[:max_chars].rstrip()


def _extract_pdf_bytes(raw_bytes: bytes, *, max_pages: int = _MAX_PDF_PAGES) -> str:
    parts: list[str] = []
    with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
        for page in pdf.pages[:max_pages]:
            page_text = (page.extract_text() or "").strip()
            if page_text:
                parts.append(page_text)
            for table in page.extract_tables() or []:
                rows = [
                    " | ".join(str(cell or "").replace("\n", " ").strip() for cell in row)
                    for row in table
                    if any(cell for cell in row)
                ]
                if len(rows) >= 2:
                    sep = " | ".join(["---"] * (rows[0].count("|") + 1))
                    parts.append(f"| {rows[0]} |\n| {sep} |\n" + "\n".join(f"| {r} |" for r in rows[1:]))
    return "\n\n".join(parts).strip()


def _extract_html_text(html: str, url: str) -> str:
    extracted = trafilatura.extract(
        html,
        url=url,
        output_format="markdown",
        include_tables=True,
        include_links=False,
        favor_recall=True,
    )
    return (extracted or "").strip()


def _download_local_sync(url: str, timeout: float) -> tuple[bytes, str, str]:
    """Download up to 5 MB via curl_cffi (with httpx fallback). Returns (bytes, content_type, err)."""
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,*/*;q=0.8"}
    try:
        resp = curl_requests.get(
            url,
            impersonate="chrome",
            timeout=timeout,
            headers=headers,
            allow_redirects=True,
        )
        if resp.status_code >= 400:
            return b"", "", f"HTTP {resp.status_code}"
        raw = bytes(resp.content[:_MAX_BODY_BYTES])
        ctype = str(resp.headers.get("content-type") or "").casefold()
        return raw, ctype, ""
    except Exception as first_exc:  # noqa: BLE001
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
                with client.stream("GET", url) as resp:
                    if resp.status_code >= 400:
                        return b"", "", f"HTTP {resp.status_code}"
                    ctype = str(resp.headers.get("content-type") or "").casefold()
                    buf = bytearray()
                    for chunk in resp.iter_bytes():
                        buf.extend(chunk)
                        if len(buf) >= _MAX_BODY_BYTES:
                            break
                    return bytes(buf[:_MAX_BODY_BYTES]), ctype, ""
        except Exception as second_exc:  # noqa: BLE001
            return b"", "", f"{type(first_exc).__name__}/{type(second_exc).__name__}"


def _fetch_local_sync(url: str, timeout: float) -> tuple[str, str, str]:
    raw, ctype, err = _download_local_sync(url, timeout)
    if err or not raw:
        return "", "local", err or "empty_response"
    is_pdf = "application/pdf" in ctype or url.casefold().split("?", 1)[0].endswith(".pdf") or raw[:4] == b"%PDF"
    try:
        if is_pdf:
            text = _extract_pdf_bytes(raw)
            return text, "local_pdf", "" if text else "empty_pdf_text"
        html = raw.decode("utf-8", errors="replace")
        text = _extract_html_text(html, url)
        if len(text) < _MIN_LOCAL_CHARS:
            return "", "local_html", f"short_extract({len(text)})"
        return text, "local_html", ""
    except Exception as exc:  # noqa: BLE001
        logger.opt(exception=exc).debug(
            "[fetch] local extract failed url={} err={}",
            sanitize_log_text(url, max_chars=120),
            summarize_error(exc),
        )
        return "", "local", f"{type(exc).__name__}: {exc}"


class WebFetcher:
    """Bounded concurrent fetcher supporting ``local_first`` / ``exa_first`` and ReplayCache."""

    def __init__(
        self,
        *,
        strategy: FetchStrategy = "local_first",
        timeout_seconds: float = 8.0,
        max_concurrency: int = 8,
        exa_client: ExaClient | None = None,
        cache: ReplayCache | None = None,
    ) -> None:
        self.strategy: FetchStrategy = strategy
        self.timeout_seconds = max(1.0, float(timeout_seconds))
        self._semaphore = asyncio.Semaphore(max(1, int(max_concurrency)))
        self.exa_client = exa_client
        self.cache = cache

    async def _try_local(self, url: str) -> tuple[str, str, str]:
        return await run_sync(_fetch_local_sync, url, self.timeout_seconds)

    async def _try_exa(self, url: str, max_chars: int) -> tuple[str, str, str]:
        if self.exa_client is None or not self.exa_client.api_key():
            return "", "exa_contents", "exa_unavailable"
        outcome = await run_sync(
            self.exa_client.fetch_contents,
            [url],
            max_characters=max(max_chars, 24_000),
            timeout_seconds=self.timeout_seconds,
        )
        if isinstance(outcome, str):
            return "", "exa_contents", outcome
        text = str(outcome.get(url) or next(iter(outcome.values()), "")).strip()
        return (text, "exa_contents", "") if text else ("", "exa_contents", "empty_exa_contents")

    async def fetch(
        self,
        url: str,
        *,
        focus_query: str = "",
        max_chars: int = 16_000,
    ) -> FetchedDocument:
        clean_url = (url or "").strip()
        if self.strategy == "none" or not clean_url:
            return FetchedDocument(url=clean_url, status="skipped", method="none")
        if not is_safe_public_url(clean_url, require_https=False):
            return FetchedDocument(url=clean_url, status="failed", error="unsafe_or_non_public_url")

        url_key = source_url_key(clean_url)
        if self.cache is not None:
            cached = self.cache.get_fetched(url_key)
            if cached and isinstance(cached.get("text"), str) and cached["text"]:
                full_text = cached["text"]
                focused = focus_extract_text(full_text, focus_query, max_chars)
                return FetchedDocument(
                    url=clean_url,
                    status="cached",
                    method=str(cached.get("method") or "cache"),
                    text=focused,
                    char_count=len(focused),
                    cached=True,
                )
            if self.cache.mode == "replay_only":
                return FetchedDocument(
                    url=clean_url,
                    status="failed",
                    method="replay_only",
                    error="replay_only_fetch_cache_miss",
                )

        channels = (
            ("local", "exa") if self.strategy == "local_first" else ("exa", "local")
        )
        errors: list[str] = []
        async with self._semaphore:
            for channel in channels:
                text, method, err = (
                    await self._try_local(clean_url)
                    if channel == "local"
                    else await self._try_exa(clean_url, max_chars)
                )
                if text:
                    if self.cache is not None:
                        self.cache.put_fetched(url_key, clean_url, {"method": method, "text": text})
                    focused = focus_extract_text(text, focus_query, max_chars)
                    return FetchedDocument(
                        url=clean_url,
                        status="ok",
                        method=method,
                        text=focused,
                        char_count=len(focused),
                        cached=False,
                    )
                if err:
                    errors.append(f"{channel}:{err}")

        err_summary = "; ".join(errors) or "fetch_failed"
        logger.debug(
            "[fetch] candidate failed url={} method={} err={}",
            sanitize_log_text(clean_url, max_chars=120),
            "+".join(channels),
            sanitize_log_text(err_summary, max_chars=200),
        )
        return FetchedDocument(
            url=clean_url,
            status="failed",
            method="+".join(channels),
            error=err_summary,
        )


__all__ = [
    "FetchStatus",
    "FetchStrategy",
    "FetchedDocument",
    "WebFetcher",
    "focus_extract_text",
    "tokenize_bilingual",
]
