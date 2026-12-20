"""Incidence-based statistical saturation tracking (MVT, Good-Turing, Chao2) and active clock."""

from __future__ import annotations

import json
import time
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from innoresearcher.core.text_io import atomic_write_text
from innoresearcher.research.schemas import GapCheckRecord


@dataclass(frozen=True, slots=True)
class RoundSaturationSnapshot:
    """Observable single-round discovery telemetry exposed to Lead VoI stopping."""

    round_idx: int
    queries_in_round: int
    raw_hits: int
    new_relevant_families: int
    new_full_text: int
    novelty_rate: float | None
    marginal_yield_per_query: float
    cumulative_mean_yield: float
    mvt_ratio: float | None
    sample_coverage_c: float | None
    chao2_unseen_lower: float | None
    empty_cells: int
    thin_cells: int


class EvidenceSaturationTracker:
    """Track per-query family incidences for MVT, Good-Turing coverage, and Chao2 bounds."""

    def __init__(self) -> None:
        self.family_query_hits: Counter[str] = Counter()
        self.snapshots: list[RoundSaturationSnapshot] = []
        self.total_queries: int = 0
        self.total_relevant_added: int = 0
        self.consecutive_zero_gain: int = 0

    def record_query_families(self, family_ids: Iterable[str]) -> int:
        """Record unique source families returned by ONE distinct executed query."""
        unique = {fid for fid in family_ids if fid}
        for fid in unique:
            self.family_query_hits[fid] += 1
        return len(unique)

    def coverage_estimates(self) -> tuple[float | None, float | None]:
        """Return incidence-based ``(good_turing_coverage, chao2_unseen_lower_bound)``."""
        counts = self.family_query_hits.values()
        total_incidences = sum(counts)
        if total_incidences <= 0:
            return None, None
        q1 = sum(1 for c in counts if c == 1)
        q2 = sum(1 for c in counts if c == 2)
        coverage = round(1.0 - (q1 / total_incidences), 3)
        unseen = round((q1 * (q1 - 1)) / (2.0 * (q2 + 1)), 1) if q1 >= 2 else 0.0
        return coverage, unseen

    def record_round(
        self,
        *,
        round_idx: int,
        queries_in_round: int,
        raw_hits: int,
        new_total_families: int,
        new_relevant_families: int,
        new_full_text: int,
        empty_cells: int,
        thin_cells: int,
    ) -> RoundSaturationSnapshot:
        """Commit one completed round and update cumulative MVT / fixed-point counters."""
        q_eff = max(1, queries_in_round)
        self.total_queries += queries_in_round
        self.total_relevant_added += new_relevant_families
        r_t = round(new_relevant_families / q_eff, 3)
        r_bar = round(self.total_relevant_added / max(1, self.total_queries), 3)
        mvt_ratio = round(r_t / r_bar, 3) if r_bar > 0 else None
        novelty = round(min(1.0, new_total_families / raw_hits), 3) if raw_hits > 0 else None
        coverage, unseen = self.coverage_estimates()

        if new_relevant_families <= 0 and new_full_text <= 0:
            self.consecutive_zero_gain += 1
        else:
            self.consecutive_zero_gain = 0

        snap = RoundSaturationSnapshot(
            round_idx=round_idx,
            queries_in_round=queries_in_round,
            raw_hits=raw_hits,
            new_relevant_families=new_relevant_families,
            new_full_text=new_full_text,
            novelty_rate=novelty,
            marginal_yield_per_query=r_t,
            cumulative_mean_yield=r_bar,
            mvt_ratio=mvt_ratio,
            sample_coverage_c=coverage,
            chao2_unseen_lower=unseen,
            empty_cells=empty_cells,
            thin_cells=thin_cells,
        )
        self.snapshots.append(snap)
        return snap

    def format_ledger(
        self,
        *,
        active_elapsed_s: float,
        time_budget_s: float | None,
        total_tokens: int,
        token_budget: int | None,
    ) -> str:
        """Render a compact Markdown ledger calibrating Lead VoI stopping."""
        time_str = (
            f"{active_elapsed_s:.0f}s / {time_budget_s:.0f}s (remaining {max(0.0, time_budget_s - active_elapsed_s):.0f}s)"
            if time_budget_s is not None
            else f"{active_elapsed_s:.0f}s / unlimited"
        )
        tok_str = (
            f"{total_tokens:,} / {token_budget:,} (remaining {max(0, token_budget - total_tokens):,})"
            if token_budget is not None
            else f"{total_tokens:,} / unlimited"
        )
        lines = [
            f"Active elapsed: {time_str} | Total tokens: {tok_str} | "
            f"Consecutive zero-gain rounds: {self.consecutive_zero_gain}",
            "| Round | Queries | +RelFam | +FullText | Novelty | r_t / r_bar (MVT) | Good-Turing C | Chao2 Unseen>= | Empty/Thin |",
            "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for s in self.snapshots:
            nov = f"{s.novelty_rate:.0%}" if s.novelty_rate is not None else "n/a"
            mvt = f"{s.marginal_yield_per_query:.2f}/{s.cumulative_mean_yield:.2f} ({s.mvt_ratio:.2f}x)" if s.mvt_ratio is not None else "n/a"
            cov = f"{s.sample_coverage_c:.2f}" if s.sample_coverage_c is not None else "n/a"
            uns = f"{s.chao2_unseen_lower:.0f}" if s.chao2_unseen_lower is not None else "n/a"
            lines.append(
                f"| {s.round_idx} | {s.queries_in_round} | +{s.new_relevant_families} | +{s.new_full_text} "
                f"| {nov} | {mvt} | {cov} | {uns} | {s.empty_cells}/{s.thin_cells} |"
            )
        lines.append(
            "Note: Because queries rotate across subtopics, treat MVT ratio (< 1.0 signals below-mean "
            "marginal yield) and Good-Turing/Chao2 as calibration signals alongside rubric closure, not mechanical cutoffs."
        )
        return "\n".join(lines)


class ActiveRunClock:
    """Resumable active-only wall clock persisted to ``artifacts/evidence_clock.json``."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._prior_seconds = self._load_prior(path)
        self._session_start = time.monotonic()

    @staticmethod
    def _load_prior(path: Path) -> float:
        if not path.is_file():
            return 0.0
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            val = float(raw.get("active_elapsed_seconds", 0.0)) if isinstance(raw, dict) else 0.0
            return max(0.0, val)
        except (OSError, ValueError, TypeError):
            return 0.0

    def elapsed(self) -> float:
        return self._prior_seconds + max(0.0, time.monotonic() - self._session_start)

    def checkpoint(self) -> float:
        total = round(self.elapsed(), 2)
        atomic_write_text(self.path, json.dumps({"active_elapsed_seconds": total}, indent=2) + "\n")
        return total


def budget_stop_reason(
    active_elapsed: float,
    time_budget: float | None,
    total_tokens: int,
    token_budget: int | None,
) -> str | None:
    """Return the first exceeded physical outer fuse, or ``None`` if within budget."""
    if time_budget is not None and active_elapsed >= time_budget:
        return "time_budget_reached"
    if token_budget is not None and total_tokens >= token_budget:
        return "token_budget_reached"
    return None


def make_gap_record(
    round_idx: int,
    *,
    is_sufficient: bool,
    new_families: int,
    snap: RoundSaturationSnapshot,
    decision: str,
    missing_gaps: list[str] | None = None,
    followup_queries: list[str] | None = None,
    hunter_targets: list[str] | None = None,
) -> GapCheckRecord:
    """Build a persisted ``GapCheckRecord`` enriched with round saturation telemetry."""
    return GapCheckRecord(
        round_idx=round_idx,
        is_sufficient=is_sufficient,
        missing_gaps=list(missing_gaps or ()),
        followup_queries=list(followup_queries or ()),
        hunter_targets=list(hunter_targets or ()),
        new_families_added=new_families,
        new_relevant_families=snap.new_relevant_families,
        new_full_text=snap.new_full_text,
        mvt_ratio=snap.mvt_ratio,
        sample_coverage_c=snap.sample_coverage_c,
        decision=decision,
    )


def forced_post_round_stop(
    *,
    round_idx: int,
    max_rounds: int | None,
    active_now: float,
    time_budget: float | None,
    tokens_now: int,
    token_budget: int | None,
    tracker: EvidenceSaturationTracker,
) -> tuple[str, bool] | None:
    """Return ``(stop_reason, is_sufficient)`` if a hard fuse, override, or zero-gain fired."""
    post_fuse = budget_stop_reason(active_now, time_budget, tokens_now, token_budget)
    if post_fuse is not None:
        return post_fuse, False
    if max_rounds is not None and round_idx >= max_rounds:
        return "max_rounds_override", False
    if tracker.consecutive_zero_gain >= 2:
        return "exhausted_zero_gain", True
    return None


__all__ = [
    "ActiveRunClock",
    "EvidenceSaturationTracker",
    "RoundSaturationSnapshot",
    "budget_stop_reason",
    "forced_post_round_stop",
    "make_gap_record",
]
