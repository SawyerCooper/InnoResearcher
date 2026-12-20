"""Stage 2: Hybrid evidence funnel (divided fan-out + coverage matrix + bounded ReAct hunters)."""

from __future__ import annotations

import asyncio
import time

from loguru import logger

from innoresearcher.core.logging import sanitize_log_text, summarize_error
from innoresearcher.core.models import EvidenceCard, StageReceipt
from innoresearcher.core.sources.citation_index import source_id_from_reference
from innoresearcher.plugins.retrieval.toolkit import RetrievedSource
from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import (
    CoverageMatrix,
    EvidenceSummary,
    GapCheckRecord,
    GapHunterTarget,
    PlannedQuery,
    ResearchPlan,
    RunRequest,
)
from innoresearcher.research.stages.evidence_extract import (
    extract_cards_concurrent,
    record_source_focus_hints,
    run_gap_check,
)
from innoresearcher.research.stages.evidence_hunter import run_gap_hunters
from innoresearcher.research.stages.evidence_matrix import (
    build_coverage_matrix,
    select_balanced_fetch_candidates,
)
from innoresearcher.research.stages.evidence_saturation import (
    ActiveRunClock,
    EvidenceSaturationTracker,
    RoundSaturationSnapshot,
    budget_stop_reason,
    forced_post_round_stop,
    make_gap_record,
)


def _normalize_query_key(q: PlannedQuery) -> str:
    adapter_key = ",".join(sorted({a.strip().casefold() for a in q.adapters if a.strip()})) or "web"
    return f"{adapter_key}:{' '.join(q.query.casefold().split())}"


def _dedup_queries(queries: list[PlannedQuery], seen: set[str], cap: int) -> list[PlannedQuery]:
    selected: list[PlannedQuery] = []
    for item in queries:
        key = _normalize_query_key(item)
        if key in seen:
            continue
        seen.add(key)
        selected.append(item)
        if len(selected) >= cap:
            break
    return selected


def _load_cached_cards(runtime: ResearchRuntime) -> list[EvidenceCard]:
    rows = runtime.store.read_jsonl("artifacts/evidence_cards.jsonl")
    cards_by_id: dict[str, EvidenceCard] = {}
    for row in rows:
        try:
            card = EvidenceCard.model_validate(row)
            cards_by_id[card.source_id] = card
        except ValueError:
            continue
    return list(cards_by_id.values())


async def _execute_search_wave(
    queries: list[PlannedQuery],
    runtime: ResearchRuntime,
    tracker: EvidenceSaturationTracker,
    *,
    topic_summary: str = "",
    focus_hints: dict[str, str] | None = None,
) -> tuple[list[RetrievedSource], int]:
    if not queries:
        return [], 0
    nested = await asyncio.gather(
        *(runtime.toolkit.search(q.query, adapters=q.adapters, limit=8) for q in queries),
        return_exceptions=True,
    )
    merged: dict[str, RetrievedSource] = {}
    raw_hits = 0
    for planned, group in zip(queries, nested, strict=True):
        if isinstance(group, list):
            raw_hits += tracker.record_query_families(src.source_family_id or src.source_id for src in group)
            if focus_hints is not None:
                record_source_focus_hints(
                    focus_hints, topic_summary=topic_summary, dimension=planned.dimension,
                    query_text=planned.query, sources=group,
                )
            for src in group:
                merged[src.source_id] = src
        elif isinstance(group, Exception):
            logger.opt(exception=group).warning("[evidence] search failed query={!r} err={}", sanitize_log_text(planned.query, max_chars=80), summarize_error(group))
    return list(merged.values()), raw_hits


async def _extract_pending_cards(
    *,
    round_idx: int,
    extracted_signature: dict[str, str],
    cards_by_id: dict[str, EvidenceCard],
    plan: ResearchPlan,
    runtime: ResearchRuntime,
    focus_hints: dict[str, str] | None = None,
) -> int:
    extract_inputs: list[tuple[RetrievedSource, str, str]] = []
    for src in runtime.toolkit.all_sources().values():
        text, kind = runtime.toolkit.read_source_text(src.source_id)
        if not text or extracted_signature.get(src.source_id) == kind:
            continue
        extract_inputs.append((src, text, kind))

    new_cards = await extract_cards_concurrent(extract_inputs, plan, runtime, focus_hints=focus_hints)
    added_count = 0
    for card in new_cards:
        if card.source_id not in cards_by_id:
            added_count += 1
        cards_by_id[card.source_id] = card
        extracted_signature[card.source_id] = card.evidence_kind
        runtime.store.append_jsonl("artifacts/evidence_cards.jsonl", card.model_dump(mode="json"))

    runtime.events.emit("evidence_cards_extracted", stage="evidence", payload={"round": round_idx, "new_cards": added_count, "total_cards": len(cards_by_id)})
    return added_count


async def _run_one_evidence_round(
    *,
    round_idx: int,
    pending_queries: list[PlannedQuery],
    pending_fetch_ids: list[str],
    pending_hunters: list[GapHunterTarget],
    fetched_ids: set[str],
    extracted_signature: dict[str, str],
    cards_by_id: dict[str, EvidenceCard],
    plan: ResearchPlan,
    runtime: ResearchRuntime,
    tracker: EvidenceSaturationTracker,
    focus_hints: dict[str, str],
) -> tuple[int, int, int]:
    ev_cfg = runtime.config.evidence
    wave_sources, raw_hits = await _execute_search_wave(
        pending_queries, runtime, tracker, topic_summary=plan.topic_summary, focus_hints=focus_hints,
    )
    runtime.events.emit("search_completed", stage="evidence", payload={"round": round_idx, "queries": len(pending_queries), "sources_found": len(wave_sources)})

    hunter_results = await run_gap_hunters(pending_hunters, plan, runtime) if pending_hunters else []
    for src in runtime.toolkit.all_sources().values():
        if src.has_full_text:
            fetched_ids.add(src.source_id)

    to_fetch = select_balanced_fetch_candidates(
        list(runtime.toolkit.all_sources().values()), plan=plan, already_fetched=fetched_ids,
        top_k=ev_cfg.fetch_top_k_per_round, requested_ids=pending_fetch_ids,
    )
    fetched_ok = 0
    if to_fetch:
        docs = await asyncio.gather(
            *(
                runtime.toolkit.fetch(
                    src.source_id,
                    focus_query=focus_hints.get(src.source_id) or plan.topic_summary,
                    max_chars=ev_cfg.fetch_max_chars,
                )
                for src in to_fetch
            )
        )
        fetched_ok = sum(1 for d in docs if d.status in {"ok", "cached"})
        fetched_ids.update(src.source_id for src in to_fetch)
        runtime.events.emit("sources_fetched", stage="evidence", payload={"round": round_idx, "attempted": len(to_fetch), "succeeded": fetched_ok})

    added_cards = await _extract_pending_cards(
        round_idx=round_idx, extracted_signature=extracted_signature,
        cards_by_id=cards_by_id, plan=plan, runtime=runtime, focus_hints=focus_hints,
    )
    logger.info("[evidence] round={} queries={} sources={} fetched={}/{} cards_added={} hunters={}", round_idx, len(pending_queries), len(wave_sources), fetched_ok, len(to_fetch), added_cards, len(hunter_results))
    return added_cards, len(hunter_results), raw_hits


def _relevant_families(cards_by_id: dict[str, EvidenceCard], runtime: ResearchRuntime) -> set[str]:
    all_srcs = runtime.toolkit.all_sources()
    return {
        (all_srcs[sid].source_family_id if sid in all_srcs and all_srcs[sid].source_family_id else sid)
        for sid, card in cards_by_id.items()
        if card.relevance in {"high", "medium"}
    }


def _total_tokens_used(runtime: ResearchRuntime) -> int:
    totals = runtime.usage_ledger.totals()
    return int(totals.get("input_tokens", 0)) + int(totals.get("output_tokens", 0))


def _snapshot_round_progress(
    round_idx: int,
    queries_in_round: int,
    raw_hits: int,
    prev_state: tuple[int, set[str], int],
    cards_by_id: dict[str, EvidenceCard],
    plan: ResearchPlan,
    runtime: ResearchRuntime,
    tracker: EvidenceSaturationTracker,
) -> tuple[CoverageMatrix, int, int, RoundSaturationSnapshot]:
    prev_families, prev_rel, prev_full_text = prev_state
    new_families = max(0, runtime.registry_store.family_count - prev_families)
    new_rel = len(_relevant_families(cards_by_id, runtime) - prev_rel)
    cur_full = sum(1 for s in runtime.toolkit.all_sources().values() if s.has_full_text)
    matrix = build_coverage_matrix(plan, cards_by_id, round_idx=round_idx)
    thin_count = sum(1 for c in matrix.cells if c.status == "thin")
    snap = tracker.record_round(
        round_idx=round_idx, queries_in_round=queries_in_round, raw_hits=raw_hits,
        new_total_families=new_families, new_relevant_families=new_rel,
        new_full_text=max(0, cur_full - prev_full_text),
        empty_cells=len(matrix.empty_keys), thin_cells=thin_count,
    )
    return matrix, new_families, thin_count, snap


def _persist_evidence_artifacts(
    *,
    runtime: ResearchRuntime,
    matrix: CoverageMatrix,
    gap_records: list[GapCheckRecord],
    summary: EvidenceSummary,
    elapsed: float,
) -> None:
    runtime.toolkit.write_sources_overview(runtime.store.path("sources", "sources_overview.md"))
    runtime.store.write_json("artifacts/coverage_matrix.json", matrix.model_dump(mode="json"))
    runtime.store.write_json(
        "artifacts/gap_checks.json",
        [rec.model_dump(mode="json") for rec in gap_records],
    )
    runtime.store.write_json("artifacts/evidence_summary.json", summary.model_dump(mode="json"))
    runtime.store.mark_stage_done(
        StageReceipt(
            stage="evidence", status="complete", duration_seconds=elapsed,
            artifacts=[
                "artifacts/evidence_cards.jsonl", "artifacts/coverage_matrix.json",
                "artifacts/gap_checks.json", "artifacts/evidence_summary.json",
                "sources/sources_overview.md",
            ],
            metadata=summary.model_dump(mode="json"),
        )
    )
    logger.info("[evidence] completed rounds={} sources={} full_text={} cards={} stop_reason={} elapsed={:.2f}s", summary.rounds_executed, summary.total_sources, summary.full_text_sources, summary.cards_extracted, summary.stop_reason, elapsed)


async def _plan_next_round(
    round_idx: int, request: RunRequest, plan: ResearchPlan, matrix: CoverageMatrix,
    new_families: int, snap: RoundSaturationSnapshot,
    cards_by_id: dict[str, EvidenceCard], executed_queries: list[str],
    seen_query_keys: set[str], fetched_ids: set[str], ledger: str, runtime: ResearchRuntime,
) -> tuple[GapCheckRecord, list[PlannedQuery], list[str], list[GapHunterTarget], bool]:
    ev_cfg = runtime.config.evidence
    gap = await run_gap_check(
        plan, matrix, cards_by_id, executed_queries, runtime,
        max_fetches=ev_cfg.fetch_top_k_per_round,
        depth=request.depth, saturation_ledger=ledger,
    )
    next_queries = _dedup_queries(gap.followup_queries, seen_query_keys, cap=16)
    next_fetches = list(dict.fromkeys(
        nid for sid in gap.source_ids_to_fetch
        if (nid := source_id_from_reference(sid)) and nid not in fetched_ids
    ))[: ev_cfg.fetch_top_k_per_round]
    next_hunters = list(gap.hunter_targets[: ev_cfg.react_gap_hunters])
    will_stop = gap.is_sufficient or (not next_queries and not next_fetches and not next_hunters)
    record = make_gap_record(
        round_idx, is_sufficient=gap.is_sufficient, new_families=new_families, snap=snap,
        decision="stop:semantic_sufficient" if will_stop else "continue",
        missing_gaps=gap.missing_gaps, followup_queries=[q.query for q in next_queries],
        hunter_targets=[h.target_key for h in next_hunters],
    )
    runtime.events.emit(
        "gap_check_completed", stage="evidence",
        payload={
            "round": round_idx, "is_sufficient": gap.is_sufficient, "missing_gaps": len(gap.missing_gaps),
            "next_queries": len(next_queries), "next_hunters": len(next_hunters),
            "new_families": new_families, "new_relevant_families": snap.new_relevant_families,
            "mvt_ratio": snap.mvt_ratio, "sample_coverage_c": snap.sample_coverage_c,
        },
    )
    return record, next_queries, next_fetches, next_hunters, will_stop


def _try_resume_evidence(runtime: ResearchRuntime) -> tuple[list[EvidenceCard], EvidenceSummary] | None:
    if not runtime.store.has_stage("evidence"):
        return None
    runtime.toolkit.hydrate_from_registry()
    cached_summary, cached_cards = runtime.store.read_json("artifacts/evidence_summary.json"), _load_cached_cards(runtime)
    if not cached_summary or not cached_cards:
        return None
    summary_obj = EvidenceSummary.model_validate(cached_summary)
    logger.info("[evidence] resumed cards={} sources={}", len(cached_cards), summary_obj.total_sources)
    return cached_cards, summary_obj


async def run_evidence_stage(
    request: RunRequest, plan: ResearchPlan, runtime: ResearchRuntime, *, cancel_event: asyncio.Event | None = None,
) -> tuple[list[EvidenceCard], EvidenceSummary]:
    """Execute Stage 2 hybrid funnel with semantic & marginal-gain stopping (no quota padding)."""
    runtime.check_cancelled(cancel_event)
    if request.resume and (resumed := _try_resume_evidence(runtime)) is not None:
        return resumed

    t0 = time.perf_counter()
    max_rounds = runtime.config.evidence.max_rounds
    time_budget = runtime.config.research.effective_time_budget(request.depth, request.time_budget_seconds)
    token_budget = runtime.config.research.effective_token_budget(request.token_budget)
    clock = ActiveRunClock(runtime.store.path("artifacts", "evidence_clock.json"))
    tracker = EvidenceSaturationTracker()
    logger.info("[evidence] started max_rounds={} time_budget={} token_budget={}", max_rounds, time_budget, token_budget)
    runtime.events.emit(
        "stage_started", stage="evidence",
        payload={"max_rounds": max_rounds, "time_budget_seconds": time_budget, "token_budget": token_budget},
    )

    seen_query_keys: set[str] = set()
    executed_queries: list[str] = []
    fetched_ids: set[str] = set()
    extracted_signature: dict[str, str] = {}
    cards_by_id: dict[str, EvidenceCard] = {}
    focus_hints: dict[str, str] = {}
    gap_records: list[GapCheckRecord] = []
    pending_queries = _dedup_queries(plan.initial_queries, seen_query_keys, cap=16)
    pending_fetch_ids: list[str] = []
    pending_hunters: list[GapHunterTarget] = []
    matrix = build_coverage_matrix(plan, cards_by_id, round_idx=0)
    stop_reason = "semantic_sufficient"
    rounds_done = 0
    hunter_runs_total = 0

    while True:
        runtime.check_cancelled(cancel_event)
        fuse = budget_stop_reason(clock.elapsed(), time_budget, _total_tokens_used(runtime), token_budget)
        if fuse is not None:
            stop_reason = fuse
            break
        rounds_done += 1
        round_idx = rounds_done
        prev_state = (
            runtime.registry_store.family_count,
            _relevant_families(cards_by_id, runtime),
            sum(1 for s in runtime.toolkit.all_sources().values() if s.has_full_text),
        )
        executed_queries.extend(q.query for q in pending_queries)
        _added, hunters_ran, raw_hits = await _run_one_evidence_round(
            round_idx=round_idx, pending_queries=pending_queries, pending_fetch_ids=pending_fetch_ids,
            pending_hunters=pending_hunters, fetched_ids=fetched_ids, extracted_signature=extracted_signature,
            cards_by_id=cards_by_id, plan=plan, runtime=runtime, tracker=tracker, focus_hints=focus_hints,
        )
        hunter_runs_total += hunters_ran
        active_now, tokens_now = clock.checkpoint(), _total_tokens_used(runtime)
        matrix, new_families, _thin_count, snap = _snapshot_round_progress(
            round_idx, len(pending_queries), raw_hits, prev_state, cards_by_id, plan, runtime, tracker,
        )
        forced = forced_post_round_stop(
            round_idx=round_idx, max_rounds=max_rounds, active_now=active_now,
            time_budget=time_budget, tokens_now=tokens_now, token_budget=token_budget, tracker=tracker,
        )
        if forced is not None:
            stop_reason, suff = forced
            gap_records.append(make_gap_record(round_idx, is_sufficient=suff, new_families=new_families, snap=snap, decision=f"stop:{stop_reason}"))
            break
        ledger = tracker.format_ledger(active_elapsed_s=active_now, time_budget_s=time_budget, total_tokens=tokens_now, token_budget=token_budget)
        rec, pending_queries, pending_fetch_ids, pending_hunters, will_stop = await _plan_next_round(
            round_idx, request, plan, matrix, new_families, snap,
            cards_by_id, executed_queries, seen_query_keys, fetched_ids, ledger, runtime,
        )
        gap_records.append(rec)
        if will_stop:
            stop_reason = "semantic_sufficient"
            break

    elapsed = round(time.perf_counter() - t0, 2)
    runtime.stage_durations["evidence"] = elapsed
    all_srcs = runtime.toolkit.all_sources()
    summary = EvidenceSummary(
        rounds_executed=rounds_done, queries_executed=len(executed_queries),
        total_sources=len(all_srcs), full_text_sources=sum(1 for s in all_srcs.values() if s.has_full_text),
        unique_families=runtime.registry_store.family_count, cards_extracted=len(cards_by_id),
        hunter_runs=hunter_runs_total, stop_reason=stop_reason,
    )
    _persist_evidence_artifacts(runtime=runtime, matrix=matrix, gap_records=gap_records, summary=summary, elapsed=elapsed)
    runtime.events.emit("stage_completed", stage="evidence", payload={"duration_seconds": elapsed, **summary.model_dump()})
    return list(cards_by_id.values()), summary


__all__ = ["run_evidence_stage"]
