"""Thread-safe, run-isolated LLM usage ledger."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from loguru import logger

from innoresearcher.core.models import utc_now_iso
from innoresearcher.core.text_io import atomic_write_json, read_json_safe

_TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_tokens")


def _percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, int(fraction * len(ordered)))], 3)


class UsageLedger:
    """Explicit, non-global usage aggregator scoped to one (task_id, rollout_id) run."""

    def __init__(self, *, run_id: str = "", entry: str = "run") -> None:
        self.run_id = run_id
        self.entry = entry
        self.started_at = utc_now_iso()
        self._lock = threading.Lock()
        self._rows: dict[tuple[str, str, str], dict[str, Any]] = {}
        self._seconds: dict[tuple[str, str, str], list[float]] = {}

    def record(
        self,
        *,
        scope: str,
        role: str,
        model: str,
        tokens: dict[str, int] | None,
        seconds: float,
        failed: bool = False,
    ) -> None:
        key = (scope, role, model)
        with self._lock:
            row = self._rows.setdefault(
                key,
                {
                    "scope": scope,
                    "role": role,
                    "model": model,
                    "calls": 0,
                    "failed_calls": 0,
                    "calls_without_usage": 0,
                    **dict.fromkeys(_TOKEN_FIELDS, 0),
                },
            )
            row["calls"] += 1
            row["failed_calls"] += int(failed)
            if tokens is None:
                row["calls_without_usage"] += int(not failed)
            else:
                for field in _TOKEN_FIELDS:
                    row[field] += int(tokens.get(field) or 0)
            self._seconds.setdefault(key, []).append(max(0.0, float(seconds)))

    def summary(self) -> list[dict[str, Any]]:
        with self._lock:
            return [
                {
                    **row,
                    "seconds_total": round(sum(self._seconds[key]), 3),
                    "seconds_p50": _percentile(self._seconds[key], 0.5),
                    "seconds_p95": _percentile(self._seconds[key], 0.95),
                }
                for key, row in sorted(self._rows.items())
            ]

    def totals(self) -> dict[str, int | float]:
        rows = self.summary()
        total_input = sum(int(r["input_tokens"]) for r in rows)
        total_cached = sum(int(r["cached_input_tokens"]) for r in rows)
        return {
            "calls": sum(int(r["calls"]) for r in rows),
            "failed_calls": sum(int(r["failed_calls"]) for r in rows),
            **{field: sum(int(r[field]) for r in rows) for field in _TOKEN_FIELDS},
            "cache_hit_ratio": round(total_cached / total_input, 4) if total_input else 0.0,
            "seconds_total": round(sum(float(r["seconds_total"]) for r in rows), 3),
        }

    def log_summary(self) -> None:
        rows = self.summary()
        if not rows:
            return
        totals = self.totals()
        logger.info(
            "[usage] {} calls={} failed={} input={} cached={} ({:.1%}) output={} reasoning={}",
            self.entry,
            totals["calls"],
            totals["failed_calls"],
            totals["input_tokens"],
            totals["cached_input_tokens"],
            totals["cache_hit_ratio"],
            totals["output_tokens"],
            totals["reasoning_tokens"],
        )

    def persist(self, path: str | Path) -> Path:
        target = Path(path)
        existing = read_json_safe(target)
        runs = list(existing.get("runs") or [])
        runs.append(
            {
                "run_id": self.run_id,
                "entry": self.entry,
                "started_at": self.started_at,
                "finished_at": utc_now_iso(),
                "totals": self.totals(),
                "calls": self.summary(),
            }
        )
        atomic_write_json(target, {"runs": runs})
        return target


__all__ = ["UsageLedger"]
