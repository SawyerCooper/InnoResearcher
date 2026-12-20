"""SSE-ready structured event stream contracts and replayable EventBus."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from innoresearcher.core.models import utc_now_iso
from innoresearcher.core.text_io import append_jsonl, read_jsonl

EventType = Literal[
    "run_started",
    "stage_started",
    "stage_completed",
    "stage_failed",
    "scout_completed",
    "plan_ready",
    "search_completed",
    "sources_fetched",
    "evidence_cards_extracted",
    "gap_hunters_completed",
    "gap_check_completed",
    "outline_ready",
    "evidence_allocated",
    "section_started",
    "section_part_written",
    "section_fallback",
    "section_completed",
    "editor_completed",
    "token_delta",
    "run_completed",
    "run_cancelled",
    "heartbeat",
]


class ResearchEvent(BaseModel):
    """Immutable, JSON/SSE-serializable event emitted during research execution."""

    model_config = ConfigDict(extra="forbid")

    seq: int = Field(ge=1)
    run_id: str
    task_id: str
    rollout_id: str = "r0"
    stage: str
    type: EventType
    timestamp: str = Field(default_factory=utc_now_iso)
    payload: dict[str, Any] = Field(default_factory=dict)

    def to_sse(self) -> str:
        """Render as a standard Server-Sent Events frame supporting ``Last-Event-ID``."""
        return f"id: {self.seq}\nevent: {self.type}\ndata: {self.model_dump_json()}\n\n"


class EventBus:
    """Thread-safe async event emitter persisting every frame to ``events.jsonl``."""

    def __init__(
        self,
        events_path: str | Path,
        *,
        run_id: str,
        task_id: str,
        rollout_id: str = "r0",
    ) -> None:
        self.events_path = Path(events_path)
        self.run_id = run_id
        self.task_id = task_id
        self.rollout_id = rollout_id
        self._lock = threading.Lock()
        self._seq = self._initial_seq()
        self._queue: asyncio.Queue[ResearchEvent | None] = asyncio.Queue()
        self._closed = False

    def _initial_seq(self) -> int:
        if not self.events_path.is_file():
            return 0
        rows = read_jsonl(self.events_path)
        if not rows:
            return 0
        last_seq = rows[-1].get("seq")
        return int(last_seq) if isinstance(last_seq, int) else len(rows)

    def emit(
        self,
        event_type: EventType,
        *,
        stage: str,
        payload: dict[str, Any] | None = None,
    ) -> ResearchEvent:
        """Assign monotonic ``seq``, append to ``events.jsonl``, and enqueue for subscribers."""
        with self._lock:
            self._seq += 1
            event = ResearchEvent(
                seq=self._seq,
                run_id=self.run_id,
                task_id=self.task_id,
                rollout_id=self.rollout_id,
                stage=stage,
                type=event_type,
                payload=dict(payload or {}),
            )
            append_jsonl(self.events_path, event.model_dump(mode="json"))
            if not self._closed:
                self._queue.put_nowait(event)
            return event

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._queue.put_nowait(None)

    async def stream(self) -> AsyncIterator[ResearchEvent]:
        """Yield emitted events in sequence until ``close()`` is called."""
        while True:
            item = await self._queue.get()
            if item is None:
                break
            yield item


def replay_events(events_path: str | Path, *, after_seq: int = 0) -> list[ResearchEvent]:
    """Load persisted events strictly newer than ``after_seq`` (for SSE reconnect)."""
    path = Path(events_path)
    if not path.is_file():
        return []
    replayed: list[ResearchEvent] = []
    for raw in read_jsonl(path):
        try:
            event = ResearchEvent.model_validate(raw)
        except ValueError:
            continue
        if event.seq > after_seq:
            replayed.append(event)
    return replayed


__all__ = [
    "EventBus",
    "EventType",
    "ResearchEvent",
    "replay_events",
]
