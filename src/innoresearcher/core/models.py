"""Minimal, flat Pydantic data contracts for the InnoResearcher core layer."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class SourceIdentityPayload(BaseModel):
    """Serializable canonical source identity stored across retrieval and registry."""

    model_config = ConfigDict(extra="forbid")

    scheme: str
    canonical_value: str
    resolvable_uri: str | None = None
    publisher: str | None = None
    accession: str = ""
    url: str = ""
    title: str = ""
    normalized_url: str = ""
    domain: str = ""
    doi: str = ""
    authors: list[str] = Field(default_factory=list)
    identifiers: dict[str, str] = Field(default_factory=dict)
    source_family_id: str = ""
    kind: str = "web"
    adapter_id: str = ""


class SourceRecord(BaseModel):
    """One cleaned, deduplicated source persisted outside LLM context."""

    model_config = ConfigDict(extra="forbid")

    source_id: str
    url: str
    title: str = ""
    published: str = ""
    adapter_id: str = "web"
    source_family_id: str = ""
    query_id: str = ""
    content_path: str = ""
    char_count: int = 0
    identity: SourceIdentityPayload | None = None


class EvidenceCard(BaseModel):
    """Compact factual card distilled from one source by the worker tier."""

    model_config = ConfigDict(extra="forbid")

    source_id: str
    relevance: Literal["high", "medium", "low"] = "medium"
    evidence_kind: Literal["full_text", "snippet"] = "snippet"
    dimension_tags: list[str] = Field(default_factory=list)
    key_facts: list[str] = Field(default_factory=list)
    quantitative_metrics: list[str] = Field(default_factory=list)
    verbatim_anchors: list[str] = Field(default_factory=list)
    counter_evidence: list[str] = Field(default_factory=list)


class StageReceipt(BaseModel):
    """Lightweight file-level checkpoint marker written upon completing a stage."""

    model_config = ConfigDict(extra="forbid")

    stage: str
    status: Literal["complete", "degraded", "failed"] = "complete"
    started_at: str = Field(default_factory=utc_now_iso)
    finished_at: str = Field(default_factory=utc_now_iso)
    duration_seconds: float = 0.0
    artifacts: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReportMetrics(BaseModel):
    """Deterministic structural and citation-grounding diagnostics for a generated report."""

    model_config = ConfigDict(extra="forbid")

    citation_precision_structural: float = 1.0
    cited_markers_total: int = 0
    effective_unique_sources: int = 0
    unique_source_families: int = 0
    unknown_source_ids_count: int = 0
    marker_residue_count: int = 0
    paragraph_repetition_ratio: float = 0.0
    heading_structure_valid: bool = True
    no_internal_id_leak: bool = True
    body_chars: int = 0


__all__ = [
    "EvidenceCard",
    "ReportMetrics",
    "SourceIdentityPayload",
    "SourceRecord",
    "StageReceipt",
    "utc_now_iso",
]
