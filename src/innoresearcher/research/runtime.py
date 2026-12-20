"""Composable runtime container and ``ResearchStrategy`` Protocol for workflows."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from innoresearcher.config import InnoResearcherConfig
from innoresearcher.core.events import EventBus
from innoresearcher.core.model_router import ModelRouter
from innoresearcher.core.sources.registry import SourceRegistryStore
from innoresearcher.core.store import TaskStore
from innoresearcher.core.usage import UsageLedger
from innoresearcher.plugins.retrieval.toolkit import ResearchToolkit
from innoresearcher.research.schemas import RunRequest, RunResult


class RunCancelledError(asyncio.CancelledError):
    """Raised when a caller triggers cooperative cancellation via ``cancel_event``."""


@dataclass(slots=True)
class ResearchRuntime:
    """Explicitly composed, run-isolated runtime passed to every strategy and stage."""

    run_id: str
    config: InnoResearcherConfig
    store: TaskStore
    router: ModelRouter
    toolkit: ResearchToolkit
    registry_store: SourceRegistryStore
    usage_ledger: UsageLedger
    events: EventBus
    stage_durations: dict[str, float] = field(default_factory=dict)

    def check_cancelled(self, cancel_event: asyncio.Event | None) -> None:
        if cancel_event is not None and cancel_event.is_set():
            raise RunCancelledError("Research run cancelled by caller")


@runtime_checkable
class ResearchStrategy(Protocol):
    """Polymorphic extension point for diverse research workflows."""

    name: str

    async def execute(
        self,
        request: RunRequest,
        runtime: ResearchRuntime,
        *,
        cancel_event: asyncio.Event | None = None,
    ) -> RunResult:
        """Run one research execution, emitting live progress onto ``runtime.events``."""


__all__ = [
    "ResearchRuntime",
    "ResearchStrategy",
    "RunCancelledError",
]
