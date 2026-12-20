"""Flat, explicit, zero-global-state configuration for InnoResearcher."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

_ENV_TOKEN_RE = re.compile(r"\$([A-Z][A-Z0-9_]*)")


def expand_env_str(value: str, env: dict[str, str] | None = None) -> str:
    """Resolve ``$ENV_VAR`` tokens against *env* (default ``os.environ``)."""
    source = env if env is not None else os.environ
    if not value or "$" not in value:
        return value

    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        return source.get(key, "")

    return _ENV_TOKEN_RE.sub(_replace, value).strip()


def resolve_secret_env(var_name: str, env: dict[str, str] | None = None) -> str:
    """Look up a credential from an environment variable name or ``$VAR`` reference."""
    if not var_name:
        return ""
    cleaned = var_name.strip()
    source = env if env is not None else os.environ
    if cleaned.startswith("$"):
        return source.get(cleaned[1:], "").strip()
    return source.get(cleaned, "").strip()


class RoleProfile(BaseModel):
    """Per-role model, concurrency, and decoding profile."""

    model_config = ConfigDict(extra="forbid")

    base_url: str = ""
    api_key_env: str = ""
    model: str
    max_concurrency: int = Field(default=8, ge=1)
    max_context_tokens: int = Field(default=32768, ge=1024)
    max_output_tokens: int = Field(default=8192, ge=64)
    timeout_seconds: float = Field(default=180.0, gt=0.0)
    max_retries: int = Field(default=2, ge=0)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    top_p: float | None = Field(default=None, gt=0.0, le=1.0)
    seed: int | None = None
    thinking_disabled: bool = True
    reasoning_effort: Literal["none", "low", "medium", "high"] | None = "none"
    extra_body: dict[str, Any] = Field(default_factory=dict)

    def resolved_base_url(self, env: dict[str, str] | None = None) -> str:
        return expand_env_str(self.base_url, env).rstrip("/")

    def resolved_api_key(self, env: dict[str, str] | None = None) -> str:
        return resolve_secret_env(self.api_key_env, env)

    def request_extra_body(self, *, enable_thinking: bool | None = None) -> dict[str, Any]:
        """Build OpenAI-compatible extra_body merged with thinking/reasoning toggles."""
        body: dict[str, Any] = dict(self.extra_body)
        if enable_thinking is True:
            body["thinking"] = {"type": "enabled"}
            body.pop("reasoning_effort", None)
            return body
        if enable_thinking is False or (self.thinking_disabled and "thinking" not in body):
            body["thinking"] = {"type": "disabled"}
        if self.reasoning_effort is not None and "reasoning_effort" not in body:
            body["reasoning_effort"] = self.reasoning_effort
        return body

    def effective_max_tokens(
        self, override: int | None = None, *, enable_thinking: bool = False
    ) -> int:
        """Compute output token cap, granting full profile headroom when stage thinking is active."""
        if enable_thinking:
            return self.max_output_tokens
        return override or self.max_output_tokens

    def effective_sampling(
        self, temperature_override: float | None = None, *, enable_thinking: bool = False
    ) -> tuple[float, float | None]:
        """Avoid greedy-decoding CoT repetition loops when stage thinking runs at temperature=0."""
        temp = self.temperature if temperature_override is None else temperature_override
        top_p = self.top_p
        if enable_thinking and temperature_override is None and temp <= 0.0:
            return 0.6, (0.95 if top_p is None else top_p)
        return temp, top_p


class ModelsConfig(BaseModel):
    """Tiered model routing: ``lead`` (planning/writing/editing) and ``worker`` (extraction/routing)."""

    model_config = ConfigDict(extra="forbid")

    lead: RoleProfile
    worker: RoleProfile
    thinking_stages: list[str] = Field(default_factory=list)

    @field_validator("thinking_stages")
    @classmethod
    def _clean_thinking_stages(cls, stages: list[str]) -> list[str]:
        return [s.strip() for s in stages if s and s.strip()]

    def thinking_enabled_for(self, stage: str) -> bool:
        """Return True when selective reasoning is configured for *stage* (exact or ``prefix:*``)."""
        cleaned = (stage or "").strip()
        if not cleaned:
            return False
        return cleaned in self.thinking_stages or cleaned.split(":", 1)[0] in self.thinking_stages

    def for_role(self, role: Literal["lead", "worker"]) -> RoleProfile:
        return self.lead if role == "lead" else self.worker


class RetrievalConfig(BaseModel):
    """Explicit configuration injected into retrieval adapters and ReplayCache."""

    model_config = ConfigDict(extra="forbid")

    default_adapters: list[str] = Field(default_factory=lambda: ["web"])
    exa_api_key_env: str = "EXA_API_KEY"
    exa_candidate_limit: int = Field(default=12, ge=1)
    exa_full_text_limit: int = Field(default=2, ge=0)
    exa_text_max_characters: int = Field(default=12000, ge=500)
    exa_http_timeout: float = Field(default=30.0, gt=0.0)
    exa_max_retries: int = Field(default=2, ge=0)
    exa_circuit_failure_threshold: int = Field(default=10, ge=1)
    http_timeout: float = Field(default=30.0, gt=0.0)
    semantic_scholar_api_key_env: str = "SEMANTIC_SCHOLAR_API_KEY"
    github_api_key_env: str = "GITHUB_API_KEY"
    nasa_ads_api_key_env: str = "NASA_ADS_API_KEY"
    fred_api_key_env: str = "FRED_API_KEY"
    nasdaq_data_link_api_key_env: str = "NASDAQ_DATA_LINK_API_KEY"
    tiingo_api_key_env: str = "TIINGO_API_KEY"
    eodhd_api_key_env: str = "EODHD_API_KEY"
    twelve_data_api_key_env: str = "TWELVE_DATA_API_KEY"
    alpha_vantage_api_key_env: str = "ALPHA_VANTAGE_API_KEY"
    finance_proxy_env: str = "FINANCE_HTTP_PROXY"
    searxng_base_url_env: str = "SEARXNG_BASE_URL"
    cache_mode: Literal["off", "read_write", "replay_only"] = "read_write"
    cache_path: str = "cache/retrieval_replay.sqlite"
    excluded_url_patterns: list[str] = Field(default_factory=list)

    @field_validator("excluded_url_patterns")
    @classmethod
    def _clean_patterns(cls, patterns: list[str]) -> list[str]:
        return [p.strip() for p in patterns if p and p.strip()]

    def secret(self, field_name: str, env: dict[str, str] | None = None) -> str:
        return resolve_secret_env(str(getattr(self, field_name, "")), env)


class EvidenceConfig(BaseModel):
    """Scout-First + hybrid divided fan-out + ReAct gap-hunter knobs."""

    model_config = ConfigDict(extra="forbid")

    scout_enabled: bool = True
    scout_query_limit: int = Field(default=4, ge=1, le=8)
    max_rounds: int | None = Field(default=None, ge=1, le=50)
    fetch_strategy: Literal["local_first", "exa_first", "none"] = "local_first"
    fetch_timeout_seconds: float = Field(default=10.0, gt=0.0)
    fetch_top_k_per_round: int = Field(default=16, ge=0, le=40)
    fetch_max_chars: int = Field(default=18000, ge=2000)
    extract_batch_size: int = Field(default=4, ge=1, le=12)
    react_gap_hunters: int = Field(default=2, ge=0, le=4)
    react_max_steps: int = Field(default=6, ge=2, le=12)


_DEFAULT_TIME_BUDGET_SECONDS: dict[str, float] = {
    "quick": 360.0,
    "standard": 1200.0,
    "deep": 2400.0,
}


class ResearchConfig(BaseModel):
    """Strategy-agnostic synthesis, writing, and physical outer-budget knobs."""

    model_config = ConfigDict(extra="forbid")

    strategy: str = "standard"
    depth: Literal["quick", "standard", "deep"] = "standard"
    min_sections: int = Field(default=3, ge=1, le=10)
    max_sections: int = Field(default=8, ge=1, le=12)
    write_mode: Literal["parallel", "sequential"] = "sequential"
    writer_max_revisions: int = Field(default=1, ge=0, le=6)
    writer_max_steps: int = Field(default=32, ge=4, le=64)
    writer_max_gap_searches: int = Field(default=0, ge=0, le=8)
    time_budget_seconds: float | None = Field(default=None, ge=0.0)
    token_budget: int | None = Field(default=None, ge=0)

    def effective_time_budget(self, depth: str, override: float | None = None) -> float | None:
        """Resolve active wall-clock budget (0 explicitly disables; None falls back to depth SLA)."""
        raw = override if override is not None else self.time_budget_seconds
        if raw is None:
            return _DEFAULT_TIME_BUDGET_SECONDS.get(depth, _DEFAULT_TIME_BUDGET_SECONDS["standard"])
        return None if raw <= 0.0 else float(raw)

    def effective_token_budget(self, override: int | None = None) -> int | None:
        """Resolve total token fuse (0 or None disables)."""
        raw = override if override is not None else self.token_budget
        if raw is None or raw <= 0:
            return None
        return int(raw)


class InnoResearcherConfig(BaseModel):
    """Top-level InnoResearcher configuration (never stored in module-level global state)."""

    model_config = ConfigDict(extra="forbid")

    profile_name: str = "default"
    models: ModelsConfig
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    evidence: EvidenceConfig = Field(default_factory=EvidenceConfig)
    research: ResearchConfig = Field(default_factory=ResearchConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> InnoResearcherConfig:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"Config YAML must be a mapping: {path}")
        return cls.model_validate(raw)


__all__ = [
    "EvidenceConfig",
    "InnoResearcherConfig",
    "ModelsConfig",
    "ResearchConfig",
    "RetrievalConfig",
    "RoleProfile",
    "expand_env_str",
    "resolve_secret_env",
]
