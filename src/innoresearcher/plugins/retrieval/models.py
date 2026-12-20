"""Typed contracts shared by retrieval adapters."""

from __future__ import annotations

import hashlib
import re
from enum import StrEnum
from typing import Any, Literal
from urllib.parse import unquote, urlparse, urlunparse
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

ContentMode = Literal["native", "summary", "highlights", "text"]


def _id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def normalize_url(url: str) -> str:
    """Return a stable URL key without tracking query or fragment."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = (parsed.hostname or "").lower().removeprefix("www.")
    if not host:
        return ""
    port = f":{parsed.port}" if parsed.port else ""
    path = unquote(parsed.path or "/")
    if path != "/":
        path = path.rstrip("/")
    return urlunparse(("https", host + port, path or "/", "", "", ""))


def normalize_title(title: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (title or "").casefold()))


class SourceType(StrEnum):
    WEB = "web"
    PRIMARY_WEB = "primary_web"
    ENCYCLOPEDIC = "encyclopedic"
    ACADEMIC = "academic"
    PREPRINT = "preprint"
    CITATION = "citation"
    BIOMEDICAL = "biomedical"
    NEWS = "news"
    GOVERNMENT = "government"
    DATASET = "dataset"
    RESEARCH_OUTPUT = "research_output"
    API = "api"
    DOCUMENT = "document"
    BOOK = "book"
    CODE = "code"
    QNA = "qna"
    CHEMISTRY = "chemistry"
    MARKET_DATA = "market_data"
    STRUCTURED_DATA = "structured_data"
    FINANCE = "finance"
    SOCIAL = "social"
    ARCHIVE = "archive"
    PATENT = "patent"
    OTHER = "other"


class KernelModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", validate_assignment=True, use_enum_values=True
    )


class SourceIdentity(KernelModel):
    """Stable identity used for de-duplication and independence accounting.

    Internal to the retrieval plugin — distinct from
    ``innoresearcher.core.models.SourceIdentityPayload``, the persisted source identity.
    Bridging between the two happens at the ``RetrievalManager`` boundary.
    """

    source_id: str = ""
    url: str = ""
    normalized_url: str = ""
    title: str = ""
    domain: str = ""
    publisher: str = ""
    external_id: str = ""
    source_type: SourceType = SourceType.WEB

    @model_validator(mode="after")
    def derive_identity(self) -> SourceIdentity:
        normalized = self.normalized_url or normalize_url(self.url)
        domain = self.domain or (urlparse(normalized).hostname or "")
        if self.external_id:
            source_id = self.source_id or f"external:{self.external_id.casefold()}"
        elif normalized:
            source_id = self.source_id or f"url:{normalized}"
        else:
            title_key = normalize_title(self.title)
            digest = hashlib.sha1(title_key.encode("utf-8")).hexdigest()[:16]
            source_id = self.source_id or f"title:{digest}"
        object.__setattr__(self, "normalized_url", normalized)
        object.__setattr__(self, "domain", domain.removeprefix("www.").casefold())
        object.__setattr__(self, "source_id", source_id)
        return self


class RetrievalCapabilities(KernelModel):
    """Registry-owned, LLM-readable routing declaration.

    ``purpose``/``boundary``/``best_for``/``not_for`` are the LLM-readable
    declaration consumed by ``build_adapter_catalog`` — adapter selection is
    an LLM decision made at query-generation time from this catalog, not a
    host-side score. ``cost_tier`` is retained as the only operational hint
    that query generation can use when two registered routes both fit.
    """

    adapter_id: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    boundary: str = Field(min_length=1)
    best_for: list[str] = Field(default_factory=list)
    not_for: list[str] = Field(default_factory=list)
    cost_tier: Literal["free", "metered"] = "free"
    content_modes: list[ContentMode] = Field(default_factory=lambda: ["native"])


class RetrievalRequest(KernelModel):
    request_id: str = Field(default_factory=lambda: _id("request"))
    query: str = Field(min_length=1)
    content_mode: ContentMode = "native"
    limit: int = Field(default=10, ge=1)
    timeout_seconds: float = Field(default=30.0, gt=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalItem(KernelModel):
    item_id: str = Field(default_factory=lambda: _id("item"))
    title: str = ""
    url: str = ""
    content: str = ""
    content_evidence_kind: Literal["verbatim", "derived", "unknown"] = "unknown"
    source_type: SourceType = SourceType.WEB
    # All evidence types this item contributes to coverage. Defaults to
    # ``[source_type]`` so single-type adapters are unchanged; multi-evidence
    # adapters (e.g. finance returning a table) declare the full set.
    evidence_types: list[SourceType] = Field(default_factory=list)
    source_identity: SourceIdentity | None = None
    score: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def ensure_source_identity(self) -> RetrievalItem:
        if self.source_identity is None:
            object.__setattr__(
                self,
                "source_identity",
                SourceIdentity(
                    url=self.url,
                    title=self.title,
                    source_type=self.source_type,
                ),
            )
        if not self.evidence_types:
            object.__setattr__(self, "evidence_types", [self.source_type])
        return self


class RetrievalResult(KernelModel):
    """Provider transport outcome; empty items are a normal completion."""

    request_id: str
    items: list[RetrievalItem] = Field(default_factory=list)
    success: bool = False
    retry_action: Literal["stop", "retry_same_input"] = "stop"
    errors: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


__all__ = [
    "KernelModel",
    "RetrievalCapabilities",
    "RetrievalItem",
    "RetrievalRequest",
    "RetrievalResult",
    "SourceIdentity",
    "SourceType",
    "normalize_title",
    "normalize_url",
]
