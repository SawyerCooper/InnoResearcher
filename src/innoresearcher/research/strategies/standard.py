"""Default strategy: Scout+Plan -> Hybrid Evidence -> Synthesize -> Allocate -> Write -> Editor."""

from __future__ import annotations

import asyncio
import time

from innoresearcher.research.runtime import ResearchRuntime
from innoresearcher.research.schemas import RunRequest, RunResult
from innoresearcher.research.stages.editor import run_editor_stage
from innoresearcher.research.stages.evidence import run_evidence_stage
from innoresearcher.research.stages.evidence_allocate import run_allocate_stage
from innoresearcher.research.stages.plan import run_plan_stage
from innoresearcher.research.stages.synthesize import run_synthesize_stage
from innoresearcher.research.stages.write import run_write_stage


class StandardResearchStrategy:
    """Five-stage evidence-grounded strategy with rolling-manuscript writing and diff-patch editing."""

    name: str = "standard"

    async def execute(
        self,
        request: RunRequest,
        runtime: ResearchRuntime,
        *,
        cancel_event: asyncio.Event | None = None,
    ) -> RunResult:
        t0 = time.perf_counter()
        plan = await run_plan_stage(request, runtime, cancel_event=cancel_event)
        cards, _summary = await run_evidence_stage(
            request, plan, runtime, cancel_event=cancel_event
        )
        blueprint = await run_synthesize_stage(
            request, plan, cards, runtime, cancel_event=cancel_event
        )
        allocation = await run_allocate_stage(
            request, plan, blueprint, cards, runtime, cancel_event=cancel_event
        )
        section_bodies = await run_write_stage(
            request,
            plan,
            blueprint,
            cards,
            runtime,
            allocation=allocation,
            cancel_event=cancel_event,
        )
        final_report, metrics = await run_editor_stage(
            request, plan, blueprint, section_bodies, runtime, cancel_event=cancel_event
        )

        elapsed = round(time.perf_counter() - t0, 2)
        usage_totals = runtime.usage_ledger.totals()
        runtime.store.write_json(
            "usage_summary.json",
            {"totals": usage_totals, "by_scope": runtime.usage_ledger.summary()},
        )
        return RunResult(
            run_id=runtime.run_id,
            task_id=request.task_id,
            rollout_id=request.rollout_id,
            strategy=self.name,
            status="complete",
            report_path=str(runtime.store.path("final_report.md")),
            report_markdown=final_report,
            metrics=metrics,
            usage_totals=usage_totals,
            duration_seconds=elapsed,
            stage_durations=dict(runtime.stage_durations),
        )


__all__ = ["StandardResearchStrategy"]
