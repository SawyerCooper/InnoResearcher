"""Tests for TaskStore atomic checkpoints and EventBus SSE replay."""

from __future__ import annotations

from pathlib import Path

from innoresearcher.core.events import EventBus, replay_events
from innoresearcher.core.models import StageReceipt
from innoresearcher.core.store import TaskStore


def test_task_store_isolation_and_checkpoints(tmp_path: Path) -> None:
    s0 = TaskStore(tmp_path, task_id="task_a", rollout_id="r0")
    s1 = TaskStore(tmp_path, task_id="task_a", rollout_id="r1")
    assert s0.run_dir != s1.run_dir

    s0.write_json("artifacts/plan.json", {"ok": True})
    assert s0.read_json("artifacts/plan.json") == {"ok": True}
    assert s1.read_json("artifacts/plan.json") == {}

    assert not s0.has_stage("plan")
    s0.mark_stage_done(StageReceipt(stage="plan", status="complete", duration_seconds=1.25))
    assert s0.has_stage("plan")
    assert not s1.has_stage("plan")


async def test_event_bus_stream_and_replay(tmp_path: Path) -> None:
    bus = EventBus(tmp_path / "events.jsonl", run_id="run_1", task_id="t1")
    e1 = bus.emit("run_started", stage="runner", payload={"depth": "quick"})
    e2 = bus.emit("stage_started", stage="plan", payload={})
    bus.close()

    assert "event: run_started" in e1.to_sse()
    streamed = [ev async for ev in bus.stream()]
    assert [ev.seq for ev in streamed] == [1, 2]
    assert [ev.seq for ev in replay_events(tmp_path / "events.jsonl", after_seq=1)] == [e2.seq]
