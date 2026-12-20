"""SQLite retrieval ReplayCache and OfflineRetriever protocol for reproducible runs."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Literal, Protocol, runtime_checkable

from innoresearcher.core.models import utc_now_iso
from innoresearcher.plugins.retrieval.models import RetrievalRequest, RetrievalResult

CacheMode = Literal["off", "read_write", "replay_only"]


class ReplayCacheMissError(LookupError):
    """Raised when ``mode='replay_only'`` has no cached entry for a query."""


def canonical_cache_key(
    adapter_id: str,
    request: RetrievalRequest,
    *,
    extra_filters: dict[str, Any] | None = None,
) -> str:
    """Stable SHA-256 key invariant to ephemeral ``request_id`` and ``timeout_seconds``."""
    normalized_query = " ".join(request.query.strip().split())
    stable_meta = {
        k: v
        for k, v in sorted(request.metadata.items())
        if k
        in {
            "start_published_date",
            "end_published_date",
            "include_domains",
            "exclude_domains",
            "category",
            "search_type",
            "full_text_limit",
            "max_characters",
        }
        and v is not None
    }
    if extra_filters:
        stable_meta.update(extra_filters)
    canonical = json.dumps(
        {
            "adapter_id": adapter_id,
            "query": normalized_query,
            "limit": request.limit,
            "content_mode": request.content_mode,
            "filters": stable_meta,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ReplayCache:
    """Thread-safe SQLite replay cache enabling zero-cost deterministic RL rollouts."""

    def __init__(
        self,
        db_path: str | Path,
        *,
        mode: CacheMode = "read_write",
    ) -> None:
        self.db_path = Path(db_path)
        self.mode: CacheMode = mode
        self._lock = threading.Lock()
        self._initialized = False

    def _ensure_schema(self) -> None:
        if self._initialized or self.mode == "off":
            return
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path, timeout=15.0) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS retrieval_cache (
                    cache_key TEXT PRIMARY KEY,
                    adapter_id TEXT NOT NULL,
                    query TEXT NOT NULL,
                    content_mode TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fetch_cache (
                    url_key TEXT PRIMARY KEY,
                    url TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
        self._initialized = True

    def get(
        self,
        adapter_id: str,
        request: RetrievalRequest,
        *,
        extra_filters: dict[str, Any] | None = None,
    ) -> RetrievalResult | None:
        if self.mode == "off":
            return None
        key = canonical_cache_key(adapter_id, request, extra_filters=extra_filters)
        with self._lock:
            if not self.db_path.is_file():
                return None
            self._ensure_schema()
            with sqlite3.connect(self.db_path, timeout=15.0) as conn:
                row = conn.execute(
                    "SELECT result_json FROM retrieval_cache WHERE cache_key = ?",
                    (key,),
                ).fetchone()
        if row is None:
            return None
        try:
            payload = json.loads(row[0])
            result = RetrievalResult.model_validate(payload)
        except Exception:
            return None
        # Re-bind request_id so callers observe a consistent response id.
        return result.model_copy(
            update={
                "request_id": request.request_id,
                "metadata": {**result.metadata, "cache_hit": True, "cache_key": key},
            }
        )

    def put(
        self,
        adapter_id: str,
        request: RetrievalRequest,
        result: RetrievalResult,
        *,
        extra_filters: dict[str, Any] | None = None,
    ) -> None:
        if self.mode != "read_write" or not result.success:
            return
        key = canonical_cache_key(adapter_id, request, extra_filters=extra_filters)
        serialized = json.dumps(result.model_dump(mode="json"), ensure_ascii=False)
        with self._lock:
            self._ensure_schema()
            with sqlite3.connect(self.db_path, timeout=15.0) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO retrieval_cache
                    (cache_key, adapter_id, query, content_mode, result_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        key,
                        adapter_id,
                        request.query,
                        request.content_mode,
                        serialized,
                        utc_now_iso(),
                    ),
                )
                conn.commit()

    def get_fetched(self, url_key: str) -> dict[str, Any] | None:
        if self.mode == "off" or not url_key:
            return None
        digest = hashlib.sha256(url_key.encode("utf-8")).hexdigest()
        with self._lock:
            if not self.db_path.is_file():
                return None
            self._ensure_schema()
            with sqlite3.connect(self.db_path, timeout=15.0) as conn:
                row = conn.execute(
                    "SELECT payload_json FROM fetch_cache WHERE url_key = ?",
                    (digest,),
                ).fetchone()
        if row is None:
            return None
        try:
            data = json.loads(row[0])
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    def put_fetched(self, url_key: str, url: str, payload: dict[str, Any]) -> None:
        if self.mode != "read_write" or not url_key:
            return
        digest = hashlib.sha256(url_key.encode("utf-8")).hexdigest()
        serialized = json.dumps(payload, ensure_ascii=False)
        with self._lock:
            self._ensure_schema()
            with sqlite3.connect(self.db_path, timeout=15.0) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO fetch_cache
                    (url_key, url, payload_json, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (digest, url, serialized, utc_now_iso()),
                )
                conn.commit()

    def count(self) -> int:
        if self.mode == "off" or not self.db_path.is_file():
            return 0
        with self._lock:
            self._ensure_schema()
            with sqlite3.connect(self.db_path, timeout=15.0) as conn:
                row = conn.execute("SELECT COUNT(*) FROM retrieval_cache").fetchone()
                return int(row[0]) if row else 0


@runtime_checkable
class OfflineRetriever(Protocol):
    """Drop-in offline corpus interface (e.g., DeepResearchGym / local BM25/Dense index)."""

    async def retrieve(
        self,
        request: RetrievalRequest,
        *,
        adapter_id: str = "offline",
    ) -> RetrievalResult:
        """Return results from a local/offline corpus without hitting external APIs."""


__all__ = [
    "CacheMode",
    "OfflineRetriever",
    "ReplayCache",
    "ReplayCacheMissError",
    "canonical_cache_key",
]
