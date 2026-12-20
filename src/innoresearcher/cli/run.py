"""``innoresearcher run`` CLI command consuming ``ResearchRunner.run_stream()`` live."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from innoresearcher import __version__
from innoresearcher.cli.doctor import load_merged_env
from innoresearcher.config import InnoResearcherConfig
from innoresearcher.core.events import ResearchEvent
from innoresearcher.core.logging import LogLevel, normalize_log_level
from innoresearcher.core.text_io import append_jsonl
from innoresearcher.research.runner import ResearchRunner
from innoresearcher.research.schemas import DepthLevel, ReportLang, RunRequest

console = Console()


def _load_query_from_jsonl(jsonl_path: Path, item_id: int) -> tuple[str, str]:
    if not jsonl_path.is_file():
        raise typer.BadParameter(f"JSONL file not found: {jsonl_path}")
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("id") == item_id:
            prompt = str(row.get("prompt") or row.get("query") or "").strip()
            if not prompt:
                raise typer.BadParameter(f"Entry id={item_id} has empty prompt")
            return f"idx-{item_id}", prompt
    raise typer.BadParameter(f"id={item_id} not found in {jsonl_path}")


def _resolve_task_and_query(
    query: str | None,
    from_jsonl: Path | None,
    item_id: int | None,
    task_id: str | None,
) -> tuple[str, str]:
    if from_jsonl is not None:
        if item_id is None:
            raise typer.BadParameter("--id is required when using --from-jsonl")
        inferred_id, text = _load_query_from_jsonl(from_jsonl, item_id)
        return (task_id or inferred_id), text
    if not query or not query.strip():
        raise typer.BadParameter("Provide a research query argument or --from-jsonl with --id")
    clean = query.strip()
    inferred = task_id or f"task_{hashlib.sha1(clean.encode('utf-8')).hexdigest()[:8]}"
    return inferred, clean


def _count_or_val(val: object) -> object:
    return len(val) if isinstance(val, list) else val


_EVENT_FORMATTERS: dict[str, Callable[[dict[str, object], str], str]] = {
    "stage_started": lambda _p, st: f"[bold cyan]▶ Stage {st}[/bold cyan] started",
    "scout_completed": lambda p, _st: f"  [cyan]Scout[/cyan]: {p.get('queries')} probes -> {p.get('sources_found')} sources",
    "plan_ready": lambda p, _st: (
        f"  [green]Plan ready[/green]: lang={p.get('report_language', '?')} | "
        f"dims={_count_or_val(p.get('dimensions'))} | rubric={p.get('rubric_items', 0)} | queries={p.get('queries')}"
    ),
    "search_completed": lambda p, _st: f"  [blue]Round {p.get('round')}[/blue] search: {p.get('queries')} queries -> {p.get('sources_found')} sources",
    "sources_fetched": lambda p, _st: f"  [blue]Round {p.get('round')}[/blue] deep-fetch: {p.get('succeeded')}/{p.get('attempted')} full-text",
    "evidence_cards_extracted": lambda p, _st: f"  [blue]Round {p.get('round')}[/blue] cards: +{p.get('new_cards')} (total {p.get('total_cards')})",
    "gap_hunters_completed": lambda p, _st: f"  [yellow]GapHunters[/yellow]: {p.get('hunters')} hunters -> +{p.get('discovered_total')} src, +{p.get('fetched_total')} full",
    "gap_check_completed": lambda p, _st: (
        f"  [magenta]GapCheck[/magenta]: sufficient={p.get('is_sufficient')} | "
        f"+rel={p.get('new_relevant_families', p.get('new_families', 0))} | "
        f"mvt={p.get('mvt_ratio')} | C={p.get('sample_coverage_c')} | "
        f"next_q={p.get('next_queries')} | hunters={p.get('next_hunters', 0)}"
    ),
    "outline_ready": lambda p, _st: f"  [green]Outline ready[/green]: {p.get('title')} ({_count_or_val(p.get('sections'))} sections)",
    "evidence_allocated": lambda p, _st: (
        f"  [cyan]Allocated[/cyan]: primary={p.get('primary_total', 0)} | "
        f"supporting={p.get('supporting_links', 0)} | unused={p.get('unused_total', 0)} | "
        f"fallback={p.get('fallback_count', 0)} ({p.get('batches', 0)} batches)"
    ),
    "section_fallback": lambda p, _st: (
        f"  [yellow]Section {escape(str(p.get('section_id', '?')))} fallback[/yellow] "
        f"({escape(str(p.get('mode', '?')))}/{escape(str(p.get('reason', '?')))}): "
        f"{escape(str(p.get('error') or 'no parts written'))}"
    ),
    "section_completed": lambda p, _st: (
        f"  [green]Section {p.get('section_id')}[/green] ({p.get('title')}): "
        f"{p.get('chars')} chars, {p.get('sources_cited')} sources, "
        f"{p.get('read_calls')} reads, {p.get('revisions')} rev"
    ),
    "stage_completed": lambda p, st: f"[bold green]✓ Stage {st}[/bold green] done in {p.get('duration_seconds', 0)}s",
    "stage_failed": lambda p, st: f"[bold red]✗ Error in {st}[/bold red]: {escape(str(p.get('error', '')))}",
}


def _format_event_line(event: ResearchEvent) -> str:
    fmt = _EVENT_FORMATTERS.get(event.type)
    if fmt is None:
        return ""
    return fmt(event.payload, escape(f"[{event.stage}]"))


def _render_final_summary(event: ResearchEvent) -> None:
    p = event.payload
    metrics = p.get("metrics") or {}
    table = Table(title="InnoResearcher Run Summary")
    table.add_column("Metric", style="bold")
    table.add_column("Value")
    table.add_row("Report Path", str(p.get("report_path") or ""))
    table.add_row("Total Duration", f"{p.get('duration_seconds', 0):.1f}s")
    table.add_row("Body Chars", str(metrics.get("body_chars", 0)))
    table.add_row(
        "Unique Sources / Families",
        f"{metrics.get('effective_unique_sources', 0)} / {metrics.get('unique_source_families', 0)}",
    )
    table.add_row("Citation Precision", str(metrics.get("citation_precision_structural", 0)))
    table.add_row("Paragraph Repetition", str(metrics.get("paragraph_repetition_ratio", 0)))
    table.add_row("Internal ID Leak Free", str(metrics.get("no_internal_id_leak", True)))
    console.print(table)


def _apply_cli_overrides(
    cfg: InnoResearcherConfig,
    *,
    fetch_strategy: str | None,
    exclude_urls: list[str],
    enable_scout: bool | None,
    write_mode: str | None,
) -> InnoResearcherConfig:
    ev_updates: dict[str, object] = {}
    if fetch_strategy:
        ev_updates["fetch_strategy"] = fetch_strategy
    if enable_scout is not None:
        ev_updates["scout_enabled"] = enable_scout
    if ev_updates:
        cfg = cfg.model_copy(update={"evidence": cfg.evidence.model_copy(update=ev_updates)})
    if exclude_urls:
        merged_patterns = [*cfg.retrieval.excluded_url_patterns, *exclude_urls]
        cfg = cfg.model_copy(
            update={"retrieval": cfg.retrieval.model_copy(update={"excluded_url_patterns": merged_patterns})}
        )
    if write_mode in {"sequential", "parallel"}:
        cfg = cfg.model_copy(
            update={"research": cfg.research.model_copy(update={"write_mode": write_mode})}
        )
    return cfg


def _export_drb_row(export_path: Path, *, item_id: int | str, prompt: str, report_path: str) -> None:
    if not report_path or not Path(report_path).is_file():
        return
    article = Path(report_path).read_text(encoding="utf-8")
    append_jsonl(export_path, {"id": item_id, "prompt": prompt, "article": article})


async def _run_cli_async(
    *,
    config_path: Path,
    env_files: list[Path],
    work_dir: Path,
    request: RunRequest,
    fetch_strategy: str | None,
    exclude_urls: list[str],
    enable_scout: bool | None,
    write_mode: str | None,
    export_drb: Path | None,
    export_id: int | str,
    log_level: LogLevel,
) -> bool:
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    env = load_merged_env(env_files)
    cfg = _apply_cli_overrides(
        InnoResearcherConfig.from_yaml(config_path),
        fetch_strategy=fetch_strategy,
        exclude_urls=exclude_urls,
        enable_scout=enable_scout,
        write_mode=write_mode,
    )
    console.print(
        Panel.fit(
            f"[bold cyan]InnoResearcher v{__version__} Research Run[/bold cyan]\n"
            f"Task: [bold]{request.task_id}[/bold] (run={request.rollout_id}) | "
            f"Strategy: {request.strategy} | Depth: {request.depth} | Write: {cfg.research.write_mode}\n"
            f"Lead: {cfg.models.lead.model} | Worker: {cfg.models.worker.model} | "
            f"Fetch: {cfg.evidence.fetch_strategy} | Scout: {cfg.evidence.scout_enabled}",
            title="Run Configuration",
        )
    )
    runner = ResearchRunner(cfg, work_dir=work_dir, env=env, log_level=log_level)
    terminal_event: ResearchEvent | None = None
    async for event in runner.run_stream(request):
        line = _format_event_line(event)
        if line:
            console.print(line)
        if event.type in {"run_completed", "run_cancelled"}:
            terminal_event = event
    if terminal_event is not None and terminal_event.type == "run_completed":
        _render_final_summary(terminal_event)
        if export_drb is not None:
            _export_drb_row(
                export_drb,
                item_id=export_id,
                prompt=request.query,
                report_path=str(terminal_event.payload.get("report_path") or ""),
            )
        return True
    return False


def run_command(
    query: Annotated[str | None, typer.Argument(help="Research question to investigate.")] = None,
    config: Annotated[Path, typer.Option("--config", "-c", help="Path to YAML config.")] = Path(
        "configs/default.yaml"
    ),
    env_file: Annotated[list[Path] | None, typer.Option("--env-file", "-e", help="Optional .env file(s).")] = None,
    from_jsonl: Annotated[Path | None, typer.Option("--from-jsonl", help="Load prompt from a JSONL benchmark file.")] = None,
    item_id: Annotated[int | None, typer.Option("--id", help="Numeric id to select from --from-jsonl.")] = None,
    task_id: Annotated[str | None, typer.Option("--task-id", help="Explicit task directory name.")] = None,
    rollout_id: Annotated[str, typer.Option("--rollout-id", help="Isolated run identifier.")] = "r0",
    strategy: Annotated[str, typer.Option("--strategy", help="Research strategy name.")] = "standard",
    depth: Annotated[DepthLevel, typer.Option("--depth", help="Depth preset: quick | standard | deep.")] = "standard",
    language: Annotated[ReportLang | None, typer.Option("--lang", help="Optional language override: zh | en.")] = None,
    write_mode: Annotated[str | None, typer.Option("--write-mode", help="Override: sequential | parallel.")] = None,
    fetch_strategy: Annotated[str | None, typer.Option("--fetch-strategy", help="Override: local_first | exa_first | none.")] = None,
    exclude_url: Annotated[list[str] | None, typer.Option("--exclude-url", help="Optional regex/substring URL pattern(s) to exclude.")] = None,
    scout: Annotated[bool | None, typer.Option("--scout/--no-scout", help="Enable/disable Stage 1a Scout orientation probe.")] = None,
    export_drb: Annotated[Path | None, typer.Option("--export-drb", help="Append {id,prompt,article} JSONL row.")] = None,
    time_budget: Annotated[float | None, typer.Option("--time-budget", help="Active Stage 2 time budget in seconds (0 = unlimited).")] = None,
    token_budget: Annotated[int | None, typer.Option("--token-budget", help="Total token outer fuse (0 = unlimited).")] = None,
    work_dir: Annotated[Path, typer.Option("--work-dir", help="Root output directory for task artifacts.")] = Path("runs"),
    log_level: Annotated[
        LogLevel,
        typer.Option(
            "--log-level",
            case_sensitive=False,
            help="Diagnostic file log level for <run_dir>/run.log: DEBUG | INFO | WARNING | ERROR.",
        ),
    ] = "INFO",
    resume: Annotated[bool, typer.Option("--resume/--no-resume", help="Skip already-completed checkpoints.")] = True,
) -> None:
    """Run an end-to-end deep research investigation and produce a cited Markdown report."""
    resolved_task_id, resolved_query = _resolve_task_and_query(query, from_jsonl, item_id, task_id)
    req = RunRequest(
        query=resolved_query,
        task_id=resolved_task_id,
        rollout_id=rollout_id,
        strategy=strategy,
        depth=depth,
        language=language,
        resume=resume,
        time_budget_seconds=time_budget,
        token_budget=token_budget,
    )
    ok = asyncio.run(
        _run_cli_async(
            config_path=config,
            env_files=env_file or [],
            work_dir=work_dir,
            request=req,
            fetch_strategy=fetch_strategy,
            exclude_urls=exclude_url or [],
            enable_scout=scout,
            write_mode=write_mode,
            export_drb=export_drb,
            export_id=item_id if item_id is not None else resolved_task_id,
            log_level=normalize_log_level(log_level),
        )
    )
    if not ok:
        raise typer.Exit(code=1)


__all__ = ["run_command"]
