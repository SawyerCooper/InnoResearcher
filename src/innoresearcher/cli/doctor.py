"""Doctor probe command verifying config, ModelRouter, retrieval adapters, and ReplayCache."""

from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path
from typing import Annotated

import typer
from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from innoresearcher import __version__
from innoresearcher.config import InnoResearcherConfig
from innoresearcher.core.metrics import compute_report_metrics
from innoresearcher.core.model_router import ModelRouter
from innoresearcher.core.models import StageReceipt
from innoresearcher.core.sources.citation_index import source_id_for_url
from innoresearcher.core.sources.identity import SourceIdentity
from innoresearcher.core.sources.output_filter import filter_output_markdown
from innoresearcher.core.sources.registry import SourceRegistryStore
from innoresearcher.core.store import TaskStore
from innoresearcher.core.usage import UsageLedger
from innoresearcher.core.writing.citations import CitationResolver
from innoresearcher.plugins.retrieval.manager import RetrievalManager, item_to_identity_payload

console = Console()


class _DoctorPing(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(description="Return 'ok'")
    echo: str = Field(description="Short echo of the requested token")


def load_merged_env(env_files: list[Path] | None) -> dict[str, str]:
    """Build an isolated environment mapping without mutating ``os.environ``."""
    merged: dict[str, str] = dict(os.environ)
    for path in env_files or []:
        if not path.is_file():
            raise FileNotFoundError(f"Env file not found: {path}")
        raw = dotenv_values(path)
        for key, value in raw.items():
            if key and value is not None:
                merged[key] = value
    return merged


def _render_adapter_table(retrieval_mgr: RetrievalManager) -> tuple[int, int]:
    caps = retrieval_mgr.registry.list_capabilities(available_only=False)
    table = Table(title=f"Registered Retrieval Adapters ({len(caps)})")
    table.add_column("Adapter", style="cyan")
    table.add_column("Available", justify="center")
    table.add_column("Cost", justify="center")
    table.add_column("Notes", style="dim")

    avail_count = 0
    for cap in sorted(caps, key=lambda c: c.adapter_id):
        avail = retrieval_mgr.registry.availability(cap.adapter_id)
        if avail.available:
            avail_count += 1
        table.add_row(
            cap.adapter_id,
            "[green]YES[/green]" if avail.available else "[yellow]NO[/yellow]",
            cap.cost_tier,
            avail.reason,
        )
    console.print(table)
    return len(caps), avail_count


def _offline_smoke_check(store: TaskStore) -> tuple[str, bool, str]:
    registry_store = SourceRegistryStore(store.run_dir)
    sample_urls = [
        ("https://arxiv.org/abs/2501.12948", "DeepSeek-R1 Technical Report"),
        ("https://example.org/research/benchmark", "Open Benchmark Study"),
    ]
    identities = [
        SourceIdentity.from_url_title(url=u, title=t).payload(adapter_id="offline_smoke")
        for u, t in sample_urls
    ]
    registry_store.register(identities)
    registry_store.save_atomic()
    citation_reg = registry_store.to_citation_registry()
    sids = [source_id_for_url(u) for u, _ in sample_urls]
    draft = (
        "## Findings\n\n"
        f"Primary evidence establishes verifiable gains [S:{sids[0]}].\n\n"
        f"Independent evaluation confirms reproducibility across splits [S:{sids[1]}]."
    )
    filtered = filter_output_markdown(draft, allowed_source_ids=citation_reg.keys(), stage="doctor")
    resolved = CitationResolver(report_language="en").resolve(filtered.markdown, citation_reg)
    metrics = compute_report_metrics(filtered.markdown, citation_reg, report_language="en")
    passed = metrics.citation_precision_structural == 1.0 and len(resolved.cited_source_ids) == 2
    detail = f"precision={metrics.citation_precision_structural}, sources={metrics.effective_unique_sources}"
    return ("Offline Sources/Citations/Metrics", passed, detail)


async def _probe_llm_roles(
    cfg: InnoResearcherConfig,
    env: dict[str, str],
    ledger: UsageLedger,
) -> tuple[bool, list[tuple[str, bool, str]]]:
    checks: list[tuple[str, bool, str]] = []
    all_ok = True
    router = ModelRouter(cfg, usage_ledger=ledger, env=env)
    try:
        for role in ("lead", "worker"):
            profile = cfg.models.for_role(role)
            base_url = profile.resolved_base_url(env)
            has_key = bool(profile.resolved_api_key(env))
            if not base_url:
                all_ok = False
                checks.append((f"LLM ({role})", False, f"base_url unresolved ({profile.base_url})"))
                continue
            try:
                res = await router.run_structured(
                    role,
                    stage=f"doctor_{role}",
                    system_prompt="You are a minimal health-check responder. Return valid JSON matching the schema.",
                    user_prompt=f"Reply with status='ok' and echo='{role}_alive'.",
                    output_type=_DoctorPing,
                    max_tokens_override=128,
                )
                ok = res.output.status.strip().lower() == "ok"
                all_ok = all_ok and ok
                checks.append(
                    (
                        f"LLM ({role})",
                        ok,
                        f"model={res.model}, key={'set' if has_key else 'empty'}, "
                        f"in={res.usage['input_tokens']}, out={res.usage['output_tokens']}, "
                        f"latency={res.latency_ms:.0f}ms",
                    )
                )
            except Exception as exc:  # noqa: BLE001
                all_ok = False
                checks.append((f"LLM ({role})", False, f"{type(exc).__name__}: {str(exc)[:140]}"))
    finally:
        await router.aclose()
    return all_ok, checks


async def _probe_retrieval_and_loop(
    retrieval_mgr: RetrievalManager,
    store: TaskStore,
    query: str,
) -> tuple[bool, list[tuple[str, bool, str]]]:
    checks: list[tuple[str, bool, str]] = []
    first = await retrieval_mgr.search_adapter("web", query, limit=2, content_mode="highlights")
    second = await retrieval_mgr.search_adapter("web", query, limit=2, content_mode="highlights")
    adapter_used = str(first.metadata.get("adapter_id") or "web")
    retrieval_ok = first.success and len(first.items) > 0
    cache_ok = second.success and bool(second.metadata.get("cache_hit"))
    checks.append((f"Retrieval ({adapter_used})", retrieval_ok, f"items={len(first.items)}, errors={first.errors[:1]}"))
    checks.append(
        (
            "ReplayCache Round-Trip",
            cache_ok,
            f"2nd_call_cache_hit={second.metadata.get('cache_hit')}, cached_rows={retrieval_mgr.cache.count()}",
        )
    )
    if not retrieval_ok:
        return False, checks

    registry_store = SourceRegistryStore(store.run_dir)
    payloads = [item_to_identity_payload(item, adapter_id=adapter_used) for item in first.items if item.url]
    registry_store.register(payloads)
    registry_store.save_atomic()
    citation_reg = registry_store.to_citation_registry()
    draft_lines = ["## Doctor Verification Synthesis", ""]
    for idx, sid in enumerate(citation_reg.keys(), start=1):
        title = citation_reg[sid]["title"]
        draft_lines.extend(
            [f"Retrieved source {idx} ({title}) provides verifiable context for the query [S:{sid}].", ""]
        )
    filtered = filter_output_markdown("\n".join(draft_lines).strip(), allowed_source_ids=citation_reg.keys(), stage="doctor")
    resolved = CitationResolver(report_language="en").resolve(filtered.markdown, citation_reg)
    metrics = compute_report_metrics(filtered.markdown, citation_reg, report_language="en")
    store.write_text("doctor_report.md", resolved.body + "\n\n" + resolved.bibliography + "\n")
    loop_ok = (
        metrics.citation_precision_structural == 1.0
        and metrics.no_internal_id_leak
        and metrics.heading_structure_valid
    )
    checks.append(
        (
            "Sources/Citations/Metrics",
            loop_ok,
            f"sources={metrics.effective_unique_sources}, families={metrics.unique_source_families}, "
            f"precision={metrics.citation_precision_structural}",
        )
    )
    return retrieval_ok and cache_ok and loop_ok, checks


async def _run_doctor_async(
    *,
    config_path: Path,
    env_files: list[Path],
    work_dir: Path,
    query: str,
    skip_live: bool,
) -> bool:
    t0 = time.perf_counter()
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    env = load_merged_env(env_files)
    cfg = InnoResearcherConfig.from_yaml(config_path)

    console.print(
        Panel.fit(
            f"[bold cyan]InnoResearcher v{__version__} Doctor[/bold cyan]\n"
            f"Profile: [bold]{cfg.profile_name}[/bold] | Config: {config_path}\n"
            f"Lead: {cfg.models.lead.model} (conc={cfg.models.lead.max_concurrency}) | "
            f"Worker: {cfg.models.worker.model} (conc={cfg.models.worker.max_concurrency})",
            title="Configuration",
        )
    )

    store = TaskStore(work_dir, task_id="doctor_probe", rollout_id="r0")
    ledger = UsageLedger()

    cache_cfg = cfg.retrieval.model_copy(
        update={"cache_mode": "read_write", "cache_path": str(store.path("cache", "doctor_replay.sqlite"))}
    )
    retrieval_mgr = RetrievalManager(cache_cfg, env=env)
    total_adapters, avail_adapters = _render_adapter_table(retrieval_mgr)
    checks: list[tuple[str, bool, str]] = [
        ("Config & Adapters", total_adapters >= 13, f"{total_adapters} registered, {avail_adapters} available")
    ]
    all_ok = total_adapters >= 13

    if skip_live:
        smoke = _offline_smoke_check(store)
        checks.append(smoke)
        all_ok = all_ok and smoke[1]
    else:
        llm_ok, llm_checks = await _probe_llm_roles(cfg, env, ledger)
        checks.extend(llm_checks)
        ret_ok, ret_checks = await _probe_retrieval_and_loop(retrieval_mgr, store, query)
        checks.extend(ret_checks)
        all_ok = all_ok and llm_ok and ret_ok

    store.write_json("usage_summary.json", {"totals": ledger.totals(), "by_scope": ledger.summary()})
    store.mark_stage_done(
        StageReceipt(
            stage="doctor",
            status="complete" if all_ok else "failed",
            duration_seconds=round(time.perf_counter() - t0, 2),
            artifacts=["usage_summary.json"],
            metadata={"skip_live": skip_live, "profile": cfg.profile_name},
        )
    )
    store_ok = store.has_stage("doctor") if all_ok else store.get_stage_receipt("doctor") is not None
    checks.append(("TaskStore Checkpoint", store_ok, str(store.run_dir)))

    summary_table = Table(title="Doctor Verification Summary")
    summary_table.add_column("Check", style="bold")
    summary_table.add_column("Status", justify="center")
    summary_table.add_column("Details")
    for name, passed, detail in checks:
        summary_table.add_row(name, "[bold green]PASS[/bold green]" if passed else "[bold red]FAIL[/bold red]", detail)
    console.print(summary_table)
    return all_ok and store_ok


def doctor(
    config: Annotated[Path, typer.Option("--config", "-c", help="Path to YAML config file.")] = Path(
        "configs/default.yaml"
    ),
    env_file: Annotated[list[Path] | None, typer.Option("--env-file", "-e", help="Optional .env file(s) loaded in order.")] = None,
    work_dir: Annotated[Path, typer.Option("--work-dir", help="Output directory for doctor probe artifacts.")] = Path("runs/doctor"),
    query: Annotated[str, typer.Option("--query", help="Minimal query for the live retrieval & cache probe.")] = "DeepSeek R1 reinforcement learning technical report",
    skip_live: Annotated[bool, typer.Option("--skip-live", help="Skip live LLM and network calls (offline smoke only).")] = False,
) -> None:
    """Verify InnoResearcher config, tiered ModelRouter, retrieval adapters, and ReplayCache."""
    ok = asyncio.run(
        _run_doctor_async(
            config_path=config,
            env_files=env_file or [],
            work_dir=work_dir,
            query=query,
            skip_live=skip_live,
        )
    )
    if not ok:
        raise typer.Exit(code=1)


__all__ = ["doctor", "load_merged_env"]
