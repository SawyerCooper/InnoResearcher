"""Tests for InnoResearcherConfig, RoleProfile, and ModelRouter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from innoresearcher.config import InnoResearcherConfig, ModelsConfig, RoleProfile
from innoresearcher.core.model_router import ModelRouter
from innoresearcher.core.usage import UsageLedger


class _SampleOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str
    score: int


def _minimal_config(*, thinking_stages: list[str] | None = None) -> InnoResearcherConfig:
    return InnoResearcherConfig(
        profile_name="unit_test",
        models=ModelsConfig(
            thinking_stages=thinking_stages or [],
            lead=RoleProfile(
                base_url="$LLM_BASE_URL",
                api_key_env="LLM_API_KEY",
                model="test-lead",
                max_concurrency=2,
                thinking_disabled=False,
                reasoning_effort=None,
            ),
            worker=RoleProfile(
                base_url="$LLM_BASE_URL",
                api_key_env="LLM_API_KEY",
                model="test-worker",
                max_concurrency=4,
                thinking_disabled=False,
                reasoning_effort=None,
            ),
        ),
    )


def test_default_yaml_loads_cleanly() -> None:
    cfg = InnoResearcherConfig.from_yaml(Path("configs/default.yaml"))
    assert cfg.profile_name == "default"
    assert cfg.research.write_mode == "sequential"
    assert cfg.models.lead.request_extra_body() == {}
    env = {"LLM_BASE_URL": "https://api.example.com/v1/", "LLM_API_KEY": "sk-test-123"}
    assert cfg.models.lead.resolved_base_url(env) == "https://api.example.com/v1"
    assert cfg.models.lead.resolved_api_key(env) == "sk-test-123"


def test_thinking_stage_toggle_and_sampling() -> None:
    cfg = _minimal_config(thinking_stages=["plan", "write"])
    assert cfg.models.thinking_enabled_for("plan")
    assert cfg.models.thinking_enabled_for("write:sec_01")
    assert not cfg.models.thinking_enabled_for("editor")
    body = cfg.models.lead.request_extra_body(enable_thinking=True)
    assert body == {"thinking": {"type": "enabled"}}
    temp, top_p = cfg.models.lead.effective_sampling(enable_thinking=True)
    assert temp == 0.6 and top_p == 0.95


async def test_model_router_structured_and_static_prefix_guard() -> None:
    def _respond(_messages: list[ModelMessage], _info: AgentInfo) -> ModelResponse:
        return ModelResponse(parts=[TextPart('{"answer": "verified", "score": 9}')])

    cfg = _minimal_config()
    ledger = UsageLedger(run_id="test_run")
    mock_model = FunctionModel(_respond)
    router = ModelRouter(
        cfg,
        usage_ledger=ledger,
        model_overrides={"lead": mock_model, "worker": mock_model},
    )
    res = await router.run_structured(
        "lead",
        stage="unit",
        system_prompt="You are a static test agent.",
        user_prompt="Return answer.",
        output_type=_SampleOut,
    )
    assert res.output == _SampleOut(answer="verified", score=9)
    assert ledger.totals()["calls"] == 1

    with pytest.raises(ValueError, match="Static prefix violation"):
        await router.run_text(
            "worker",
            stage="unit_bad",
            system_prompt="Generated at 2026-12-20T10:00:00",
            user_prompt="Hello",
        )

    await router.aclose()


def test_config_rejects_unknown_fields() -> None:
    payload: dict[str, Any] = {
        "models": {
            "lead": {"model": "m1"},
            "worker": {"model": "m2"},
        },
        "unexpected_key": True,
    }
    with pytest.raises(ValueError):
        InnoResearcherConfig.model_validate(payload)
