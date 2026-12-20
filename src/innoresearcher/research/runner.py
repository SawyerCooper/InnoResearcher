"""Top-level ``ResearchRunner`` coordinating runtime wiring, strategy dispatch, and SSE streaming."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

from loguru import logger
from pydantic_ai.models import Model

from innoresearcher.config import InnoResearcherConfig
from innoresearcher.core.events import EventBus, ResearchEvent
from innoresearcher.core.logging import normalize_log_level, run_log_scope, summarize_error
from innoresearcher.core.model_router import ModelRouter, RoleName
from innoresearcher.core.sources.registry import SourceRegistryStore
from innoresearcher.core.store import TaskStore
from innoresearcher.core.usage import UsageLedger
from innoresearcher.plugins.retrieval.cache import OfflineRetriever
from innoresearcher.plugins.retrieval.exa_client import ExaClient
from innoresearcher.plugins.retrieval.fetcher import WebFetcher
from innoresearcher.plugins.retrieval.manager import RetrievalManager
from innoresearcher.plugins.retrieval.toolkit import ResearchToolkit
from innoresearcher.research.runtime import ResearchRuntime, ResearchStrategy, RunCancelledError
from innoresearcher.research.schemas import RunRequest, RunResult
from innoresearcher.research.strategies.standard import StandardResearchStrategy


class ResearchRunner:
    """Run-isolated orchestrator exposing ``run()`` and SSE-ready ``run_stream()``."""

    def __init__(
        self,
        config: InnoResearcherConfig,
        *,
        work_dir: str | Path = "runs",
        env: dict[str, str] | None = None,
        model_overrides: dict[RoleName, Model] | None = None,
        offline_retriever: OfflineRetriever | None = None,
        fetcher: WebFetcher | None = None,
        strategies: dict[str, ResearchStrategy] | None = None,
        log_level: str = "INFO",
    ) -> None:
        self.config = config
        self.work_dir = Path(work_dir)
        self._log_level = normalize_log_level(log_level)
        self._env = dict(env) if env is not None else None
        self._model_overrides = dict(model_overrides or {})
        self._offline_retriever = offline_retriever
        self._fetcher_override = fetcher
        self._strategies: dict[str, ResearchStrategy] = {
            "standard": StandardResearchStrategy(),
            **(strategies or {}),
        }

    def register_strategy(self, strategy: ResearchStrategy) -> None:
        self._strategies[strategy.name] = strategy

    def available_strategies(self) -> list[str]:
        return sorted(self._strategies.keys())

    def _resolve_strategy(self, name: str) -> ResearchStrategy:
        key = (name or self.config.research.strategy or "standard").strip()
        if key not in self._strategies:
            raise KeyError(
                f"Unknown research strategy {key!r}. Available: {self.available_strategies()}"
            )
        return self._strategies[key]

    def _build_runtime(self, request: RunRequest) -> ResearchRuntime:
        run_id = f"run_{uuid4().hex[:10]}"
        store = TaskStore(
            self.work_dir,
            task_id=request.task_id,
            rollout_id=request.rollout_id,
        )
        ledger = UsageLedger(run_id=run_id, entry=request.strategy)
        events = EventBus(
            store.path("events.jsonl"),
            run_id=run_id,
            task_id=request.task_id,
            rollout_id=request.rollout_id,
        )
        router = ModelRouter(
            self.config,
            usage_ledger=ledger,
            env=self._env,
            model_overrides=self._model_overrides,
        )
        retrieval_mgr = RetrievalManager(
            self.config.retrieval,
            offline_retriever=self._offline_retriever,
            env=self._env,
            base_dir=self.work_dir,
        )
        exa_client = ExaClient(self.config.retrieval, env=self._env)
        fetcher = self._fetcher_override or WebFetcher(
            strategy=self.config.evidence.fetch_strategy,
            timeout_seconds=self.config.evidence.fetch_timeout_seconds,
            exa_client=exa_client,
            cache=retrieval_mgr.cache,
        )
        registry_store = SourceRegistryStore(store.run_dir)
        toolkit = ResearchToolkit(
            retrieval_manager=retrieval_mgr,
            fetcher=fetcher,
            registry_store=registry_store,
            raw_dir=store.path("sources", "raw"),
            default_fetch_max_chars=self.config.evidence.fetch_max_chars,
        )
        return ResearchRuntime(
            run_id=run_id,
            config=self.config,
            store=store,
            router=router,
            toolkit=toolkit,
            registry_store=registry_store,
            usage_ledger=ledger,
            events=events,
        )

    async def _execute_with_lifecycle(
        self,
        request: RunRequest,
        runtime: ResearchRuntime,
        *,
        cancel_event: asyncio.Event | None = None,
    ) -> RunResult:
        with run_log_scope(runtime.store.path("run.log"), run_id=runtime.run_id, level=self._log_level):
            strategy = self._resolve_strategy(request.strategy)
            t0 = time.perf_counter()
            logger.info(
                "[runner] started task={} rollout={} strategy={} depth={} resume={} log_level={}",
                request.task_id,
                request.rollout_id,
                strategy.name,
                request.depth,
                request.resume,
                self._log_level,
            )
            runtime.events.emit(
                "run_started",
                stage="runner",
                payload={"strategy": strategy.name, "depth": request.depth, "query": request.query[:200]},
            )
            try:
                result = await strategy.execute(request, runtime, cancel_event=cancel_event)
                runtime.usage_ledger.log_summary()
                logger.info(
                    "[runner] completed status={} duration={:.2f}s",
                    result.status,
                    result.duration_seconds,
                )
                runtime.events.emit(
                    "run_completed",
                    stage="runner",
                    payload={
                        "status": result.status,
                        "report_path": result.report_path,
                        "duration_seconds": result.duration_seconds,
                        "metrics": result.metrics.model_dump(mode="json"),
                    },
                )
                return result
            except RunCancelledError:
                elapsed = round(time.perf_counter() - t0, 2)
                logger.warning("[runner] cancelled duration={:.2f}s", elapsed)
                runtime.events.emit("run_cancelled", stage="runner", payload={"duration_seconds": elapsed})
                return RunResult(
                    run_id=runtime.run_id,
                    task_id=request.task_id,
                    rollout_id=request.rollout_id,
                    strategy=strategy.name,
                    status="cancelled",
                    usage_totals=runtime.usage_ledger.totals(),
                    duration_seconds=elapsed,
                    stage_durations=dict(runtime.stage_durations),
                )
            except Exception as exc:
                elapsed = round(time.perf_counter() - t0, 2)
                err_text = summarize_error(exc, max_chars=300)
                logger.opt(exception=exc).error("[runner] failed duration={:.2f}s err={}", elapsed, err_text)
                runtime.events.emit(
                    "stage_failed",
                    stage="runner",
                    payload={"error": err_text},
                )
                raise
            finally:
                await runtime.router.aclose()
                runtime.events.close()

    async def run(
        self,
        request: RunRequest,
        *,
        cancel_event: asyncio.Event | None = None,
    ) -> RunResult:
        """Execute one research run and return the structured ``RunResult``."""
        runtime = self._build_runtime(request)
        return await self._execute_with_lifecycle(request, runtime, cancel_event=cancel_event)

    async def run_stream(
        self,
        request: RunRequest,
        *,
        cancel_event: asyncio.Event | None = None,
    ) -> AsyncIterator[ResearchEvent]:
        """Yield live ``ResearchEvent`` frames as stages execute (directly consumable by SSE/CLI)."""
        runtime = self._build_runtime(request)
        worker = asyncio.create_task(
            self._execute_with_lifecycle(request, runtime, cancel_event=cancel_event)
        )
        try:
            async for event in runtime.events.stream():
                yield event
            await worker
        finally:
            if not worker.done():
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)


__all__ = ["ResearchRunner"]
