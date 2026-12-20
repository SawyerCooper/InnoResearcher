"""Tiered PydanticAI model router with per-role concurrency and static prefix guard."""

from __future__ import annotations

import asyncio
import hashlib
import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

import httpx
from loguru import logger
from openai import AsyncOpenAI
from pydantic import BaseModel
from pydantic_ai import Agent, NativeOutput, PromptedOutput, ToolOutput, UsageLimits
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIChatModel, OpenAIChatModelSettings
from pydantic_ai.providers.openai import OpenAIProvider

from innoresearcher.config import InnoResearcherConfig, RoleProfile
from innoresearcher.core.logging import summarize_error
from innoresearcher.core.usage import UsageLedger

T = TypeVar("T")
RoleName = Literal["lead", "worker"]
StructuredMode = Literal["prompted", "tool", "native"]

_VOLATILE_PREFIX_RE = re.compile(
    r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\b"
    r"|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    re.IGNORECASE,
)


@dataclass(slots=True)
class ModelCallResult(Generic[T]):
    """Structured result returned by ``ModelRouter.run_structured`` / ``run_text``."""

    output: T
    role: RoleName
    stage: str
    model: str
    usage: dict[str, int]
    latency_ms: float
    raw_output: str


def _wrap_output_type(output_type: Any, mode: StructuredMode) -> Any:
    if output_type is str:
        return str
    if mode == "prompted":
        return PromptedOutput(output_type)
    if mode == "native":
        return NativeOutput(output_type)
    return ToolOutput(output_type)


class ModelRouter:
    """Explicit, non-global router for ``lead`` and ``worker`` tiers."""

    def __init__(
        self,
        config: InnoResearcherConfig,
        *,
        usage_ledger: UsageLedger | None = None,
        env: dict[str, str] | None = None,
        model_overrides: dict[RoleName, Model] | None = None,
        strict_static_prefix: bool = True,
    ) -> None:
        self.config = config
        self.usage_ledger = usage_ledger
        self._env = env
        self._model_overrides = dict(model_overrides or {})
        self._strict_static_prefix = strict_static_prefix
        self._semaphores: dict[RoleName, asyncio.Semaphore] = {
            "lead": asyncio.Semaphore(config.models.lead.max_concurrency),
            "worker": asyncio.Semaphore(config.models.worker.max_concurrency),
        }
        self._models: dict[RoleName, Model] = {}
        self._http_clients: list[httpx.AsyncClient] = []
        self._prefix_hashes: dict[tuple[RoleName, str], str] = {}

    async def aclose(self) -> None:
        for client in self._http_clients:
            await client.aclose()
        self._http_clients.clear()

    async def __aenter__(self) -> ModelRouter:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.aclose()

    def profile(self, role: RoleName) -> RoleProfile:
        return self.config.models.for_role(role)

    def _build_settings(
        self,
        profile: RoleProfile,
        *,
        max_tokens_override: int | None = None,
        temperature_override: float | None = None,
        seed_override: int | None = None,
        enable_thinking: bool | None = None,
    ) -> OpenAIChatModelSettings:
        temp, top_p = profile.effective_sampling(
            temperature_override, enable_thinking=bool(enable_thinking)
        )
        settings: dict[str, Any] = {
            "max_tokens": profile.effective_max_tokens(
                max_tokens_override, enable_thinking=bool(enable_thinking)
            ),
            "temperature": temp,
            "timeout": profile.timeout_seconds,
        }
        if top_p is not None:
            settings["top_p"] = top_p
        effective_seed = profile.seed if seed_override is None else seed_override
        if effective_seed is not None:
            settings["seed"] = effective_seed
        extra_body = profile.request_extra_body(enable_thinking=enable_thinking)
        if extra_body:
            settings["extra_body"] = extra_body
        return OpenAIChatModelSettings(**settings)

    def get_model(self, role: RoleName) -> Model:
        if role in self._model_overrides:
            return self._model_overrides[role]
        if role in self._models:
            return self._models[role]
        profile = self.profile(role)
        http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(profile.timeout_seconds, connect=20.0),
            trust_env=False,
        )
        self._http_clients.append(http_client)
        openai_client = AsyncOpenAI(
            base_url=profile.resolved_base_url(self._env) or None,
            api_key=profile.resolved_api_key(self._env) or "EMPTY",
            max_retries=profile.max_retries,
            http_client=http_client,
        )
        model = OpenAIChatModel(
            model_name=profile.model, provider=OpenAIProvider(openai_client=openai_client)
        )
        self._models[role] = model
        return model

    def _check_static_prefix(self, role: RoleName, stage: str, system_prompt: str) -> None:
        if self._strict_static_prefix and _VOLATILE_PREFIX_RE.search(system_prompt):
            raise ValueError(
                f"Static prefix violation in ({role}, {stage}): system_prompt contains a "
                "volatile timestamp or UUID that breaks prefix caching."
            )
        digest = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()[:16]
        key = (role, stage)
        prev = self._prefix_hashes.get(key)
        if prev is not None and prev != digest:
            logger.warning(
                "[model_router] prefix drifted role={} stage={} ({} -> {})",
                role,
                stage,
                prev,
                digest,
            )
        self._prefix_hashes[key] = digest

    def build_agent(
        self,
        role: RoleName,
        *,
        output_type: Any = str,
        system_prompt: str,
        tools: Sequence[Any] = (),
        retries: int = 2,
        structured_mode: StructuredMode = "prompted",
        max_tokens_override: int | None = None,
        temperature_override: float | None = None,
        seed_override: int | None = None,
        enable_thinking: bool | None = None,
    ) -> Agent[Any, Any]:
        settings = self._build_settings(
            self.profile(role),
            max_tokens_override=max_tokens_override,
            temperature_override=temperature_override,
            seed_override=seed_override,
            enable_thinking=enable_thinking,
        )
        return Agent(
            model=self.get_model(role),
            output_type=_wrap_output_type(output_type, structured_mode),
            instructions=system_prompt,
            model_settings=settings,
            retries=retries,
            tools=list(tools),
        )

    def _record_success(
        self,
        *,
        role: RoleName,
        stage: str,
        model_name: str,
        result: Any,
        elapsed_s: float,
    ) -> ModelCallResult[Any]:
        run_usage = result.usage
        usage_dict = {
            "input_tokens": int(run_usage.input_tokens or 0),
            "cached_input_tokens": int(run_usage.cache_read_tokens or 0),
            "output_tokens": int(run_usage.output_tokens or 0),
            "reasoning_tokens": int(run_usage.output_reasoning_tokens or 0),
        }
        if self.usage_ledger is not None:
            self.usage_ledger.record(
                scope=stage, role=role, model=model_name, tokens=usage_dict, seconds=elapsed_s
            )
        val = result.output
        raw_output = val.model_dump_json() if isinstance(val, BaseModel) else str(val)
        logger.debug(
            "[llm] ok role={} stage={} model={} elapsed={:.2f}s in={} cached={} out={}",
            role,
            stage,
            model_name,
            elapsed_s,
            usage_dict["input_tokens"],
            usage_dict["cached_input_tokens"],
            usage_dict["output_tokens"],
        )
        return ModelCallResult(
            output=val,
            role=role,
            stage=stage,
            model=model_name,
            usage=usage_dict,
            latency_ms=round(elapsed_s * 1000.0, 2),
            raw_output=raw_output,
        )

    async def run_structured(
        self,
        role: RoleName,
        *,
        stage: str,
        system_prompt: str,
        user_prompt: str,
        output_type: type[T],
        tools: Sequence[Any] = (),
        deps: Any = None,
        retries: int = 2,
        structured_mode: StructuredMode = "prompted",
        max_tokens_override: int | None = None,
        temperature_override: float | None = None,
        seed_override: int | None = None,
        usage_limits: UsageLimits | None = None,
        event_stream_handler: Any = None,
        capabilities: Sequence[Any] = (),
    ) -> ModelCallResult[T]:
        """Execute one role-scoped call with concurrency semaphore and usage tracking."""
        self._check_static_prefix(role, stage, system_prompt)
        profile = self.profile(role)
        agent = self.build_agent(
            role,
            output_type=output_type,
            system_prompt=system_prompt,
            tools=tools,
            retries=retries,
            structured_mode=structured_mode,
            max_tokens_override=max_tokens_override,
            temperature_override=temperature_override,
            seed_override=seed_override,
            enable_thinking=True if self.config.models.thinking_enabled_for(stage) else None,
        )
        run_kwargs: dict[str, Any] = {"deps": deps}
        if usage_limits is not None:
            run_kwargs["usage_limits"] = usage_limits
        if event_stream_handler is not None:
            run_kwargs["event_stream_handler"] = event_stream_handler
        if capabilities:
            run_kwargs["capabilities"] = list(capabilities)

        sem = self._semaphores.setdefault(role, asyncio.Semaphore(profile.max_concurrency))
        t0 = time.perf_counter()
        async with sem:
            try:
                result = await agent.run(user_prompt, **run_kwargs)
            except Exception as exc:
                elapsed_s = time.perf_counter() - t0
                logger.opt(exception=exc).debug(
                    "[llm] failed role={} stage={} model={} elapsed={:.2f}s err={}",
                    role,
                    stage,
                    profile.model,
                    elapsed_s,
                    summarize_error(exc),
                )
                if self.usage_ledger is not None:
                    self.usage_ledger.record(
                        scope=stage,
                        role=role,
                        model=profile.model,
                        tokens=None,
                        seconds=elapsed_s,
                        failed=True,
                    )
                raise
        return self._record_success(
            role=role,
            stage=stage,
            model_name=profile.model,
            result=result,
            elapsed_s=time.perf_counter() - t0,
        )

    async def run_text(
        self,
        role: RoleName,
        *,
        stage: str,
        system_prompt: str,
        user_prompt: str,
        **kwargs: Any,
    ) -> ModelCallResult[str]:
        return await self.run_structured(
            role,
            stage=stage,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            output_type=str,
            **kwargs,
        )


__all__ = ["ModelCallResult", "ModelRouter", "RoleName", "StructuredMode"]
