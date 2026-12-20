"""Tests for source identity, citation whitelist filtering, resolution, and metrics."""

from __future__ import annotations

from pathlib import Path

from innoresearcher.core.metrics import compute_paragraph_repetition_ratio, compute_report_metrics
from innoresearcher.core.sources.citation_index import source_id_for_url
from innoresearcher.core.sources.identity import SourceIdentity
from innoresearcher.core.sources.output_filter import filter_output_markdown
from innoresearcher.core.sources.registry import SourceRegistryStore
from innoresearcher.core.writing.citations import CitationResolver, normalize_draft_citations


def test_source_registry_citation_whitelist_and_metrics(tmp_path: Path) -> None:
    store = SourceRegistryStore(tmp_path)
    urls = [
        ("https://arxiv.org/abs/2501.12948", "Reasoning Model Report"),
        ("https://example.org/studies/evaluation", "Independent Benchmark Study"),
    ]
    store.register(
        [
            SourceIdentity.from_url_title(url=u, title=t).payload(adapter_id="web")
            for u, t in urls
        ]
    )
    store.save_atomic()

    reloaded = SourceRegistryStore(tmp_path)
    citation_reg = reloaded.to_citation_registry()
    sid_a = source_id_for_url(urls[0][0])
    sid_b = source_id_for_url(urls[1][0])
    assert sid_a in citation_reg and sid_b in citation_reg

    raw = (
        "## Empirical Findings\n\n"
        f"Reasoning quality improves significantly [S:{sid_a}] and generalizes across splits "
        f"[S:{sid_b}]. Unregistered marker [S:deadbeef0000] must be removed.\n"
    )
    normalized = normalize_draft_citations(raw)
    filtered = filter_output_markdown(normalized, allowed_source_ids=citation_reg.keys(), stage="test")
    assert "deadbeef0000" not in filtered.markdown
    assert len(filtered.removed) == 1

    resolved = CitationResolver(report_language="en").resolve(filtered.markdown, citation_reg)
    assert "[1]" in resolved.body and "[2]" in resolved.body
    assert "https://arxiv.org/abs/2501.12948" in resolved.bibliography

    metrics = compute_report_metrics(filtered.markdown, citation_reg, report_language="en")
    assert metrics.citation_precision_structural == 1.0
    assert metrics.effective_unique_sources == 2
    assert metrics.unique_source_families == 2
    assert metrics.unknown_source_ids_count == 0
    assert metrics.no_internal_id_leak is True
    assert metrics.heading_structure_valid is True


def test_paragraph_repetition_ratio_detects_duplicates() -> None:
    unique_body = (
        "First paragraph analyzes grid-scale lithium iron phosphate battery economics in detail.\n\n"
        "Second paragraph examines transmission interconnection queues across regional operators.\n"
    )
    dup_para = (
        "Repeated benchmark observations show consistent efficiency improvements across all tested "
        "workloads when multi-round evidence filtering is enabled in production pipelines."
    )
    repeated_body = f"{dup_para}\n\n{dup_para}\n"
    assert compute_paragraph_repetition_ratio(unique_body) == 0.0
    assert compute_paragraph_repetition_ratio(repeated_body) > 0.8
