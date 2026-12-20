"""Rollout-isolated, pure-file atomic checkpoint storage (zero database dependency)."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from innoresearcher.core.models import StageReceipt
from innoresearcher.core.text_io import (
    append_jsonl,
    atomic_write_json,
    atomic_write_text,
    read_json_safe,
    read_jsonl,
    read_text_safe,
)


class TaskStore:
    """File-level artifact & checkpoint store isolated by ``(task_id, rollout_id)``.

    Supports concurrent multi-run execution on the same task without
    shared mutable state or external database checkpointers.
    """

    def __init__(
        self,
        root_dir: str | Path,
        *,
        task_id: str,
        rollout_id: str = "r0",
    ) -> None:
        self.root_dir = Path(root_dir)
        self.task_id = task_id
        self.rollout_id = rollout_id
        self.run_dir = self.root_dir / task_id / rollout_id
        self._jsonl_lock = threading.Lock()
        self.run_dir.mkdir(parents=True, exist_ok=True)

    def path(self, *parts: str) -> Path:
        return self.run_dir.joinpath(*parts)

    def stage_receipt_path(self, stage: str) -> Path:
        return self.path("checkpoints", f"{stage}.done.json")

    def has_stage(self, stage: str) -> bool:
        receipt = self.get_stage_receipt(stage)
        return receipt is not None and receipt.status in {"complete", "degraded"}

    def get_stage_receipt(self, stage: str) -> StageReceipt | None:
        raw = read_json_safe(self.stage_receipt_path(stage))
        if not raw:
            return None
        try:
            return StageReceipt.model_validate(raw)
        except Exception:  # noqa: BLE001
            return None

    def mark_stage_done(self, receipt: StageReceipt) -> Path:
        target = self.stage_receipt_path(receipt.stage)
        atomic_write_json(target, receipt.model_dump(mode="json"))
        return target

    def write_json(self, rel_path: str, payload: Any) -> Path:
        target = self.path(rel_path)
        atomic_write_json(target, payload)
        return target

    def read_json(self, rel_path: str) -> dict[str, Any]:
        return read_json_safe(self.path(rel_path))

    def write_text(self, rel_path: str, content: str) -> Path:
        target = self.path(rel_path)
        atomic_write_text(target, content)
        return target

    def read_text(self, rel_path: str) -> str:
        return read_text_safe(self.path(rel_path))

    def append_jsonl(self, rel_path: str, record: dict[str, Any]) -> Path:
        target = self.path(rel_path)
        with self._jsonl_lock:
            append_jsonl(target, record)
        return target

    def read_jsonl(self, rel_path: str) -> list[dict[str, Any]]:
        return read_jsonl(self.path(rel_path))


__all__ = ["TaskStore"]
