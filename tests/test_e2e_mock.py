"""Mocked end-to-end 5-stage pipeline, prompt integrity, and CLI smoke tests."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from typer.testing import CliRunner

from innoresearcher.cli import app as cli_app
from innoresearcher.config import (
    EvidenceConfig,
    InnoResearcherConfig,
    ModelsConfig,
    ResearchConfig,
    RetrievalConfig,
    RoleProfile,
)
from innoresearcher.core.sources.citation_index import source_id_for_url
from innoresearcher.plugins.retrieval.fetcher import WebFetcher
from innoresearcher.plugins.retrieval.models import RetrievalItem, RetrievalRequest, RetrievalResult
from innoresearcher.research.prompts import list_prompts, load_prompt, writer_system_prompt
from innoresearcher.research.runner import ResearchRunner
from innoresearcher.research.schemas import RunRequest

_URL_A = "https://energy.example.org/lfp-costs-2025"
_URL_B = "https://grid.example.org/storage-reliability-2025"
_SID_A = source_id_for_url(_URL_A)
_SID_B = source_id_for_url(_URL_B)


class _MockRetriever:
    async def retrieve(self, request: RetrievalRequest, *, adapter_id: str) -> RetrievalResult:
        return RetrievalResult(
            request_id=request.request_id,
            success=True,
            items=[
                RetrievalItem(
                    title="Grid LFP Battery Cost Review 2025",
                    url=_URL_A,
                    content="Utility-scale LFP pack costs declined 18% year-over-year to USD 115/kWh in 2025.",
                ),
                RetrievalItem(
                    title="Storage Reliability Assessment 2025",
                    url=_URL_B,
                    content="Four-hour battery dispatch achieved 98.4% availability across peak summer load events.",
                ),
            ],
            metadata={"adapter_id": adapter_id},
        )


def _build_mock_model() -> FunctionModel:
    def _handler(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        tool_names = {t.name for t in info.function_tools}
        out_tools = {t.name for t in info.output_tools}
        user_blob = "\n".join(
            str(part.content)
            for msg in messages
            for part in msg.parts
            if hasattr(part, "content")
        )

        # Stage 4 section writer ReAct tool loop
        if "write_section_part" in tool_names and "finalize_section" in tool_names:
            tool_returns = sum(
                1 for msg in messages for part in msg.parts if part.part_kind == "tool-return"
            )
            if tool_returns == 0:
                sid = _SID_A if "Cost Dynamics" in user_blob else _SID_B
                body = (
                    f"Empirical observations demonstrate clear progress in utility-scale storage "
                    f"performance and deployment economics [S:{sid}]. "
                    f"Cross-referencing independent assessments confirms consistent gains [S:{_SID_A}][S:{_SID_B}]."
                )
                return ModelResponse(
                    parts=[
                        ToolCallPart(
                            tool_name="write_section_part",
                            args={"heading": "", "body_markdown": body},
                            tool_call_id="call_write_1",
                        )
                    ]
                )
            if tool_returns == 1:
                return ModelResponse(
                    parts=[
                        ToolCallPart(
                            tool_name="finalize_section",
                            args={},
                            tool_call_id="call_fin_1",
                        )
                    ]
                )
            return ModelResponse(parts=[TextPart("Section completed.")])

        # Stage 5 Global Editor (structured_mode="tool")
        if out_tools:
            tool_name = next(iter(out_tools))
            return ModelResponse(
                parts=[
                    ToolCallPart(
                        tool_name=tool_name,
                        args={
                            "report_title": "Utility-Scale Battery Storage Outlook 2025",
                            "opening_heading": "Executive Summary",
                            "closing_heading": "Conclusion and Implications",
                            "executive_summary": (
                                f"Utility-scale LFP storage reached USD 115/kWh [S:{_SID_A}] while "
                                f"maintaining 98.4% peak availability [S:{_SID_B}]."
                            ),
                            "conclusion_markdown": (
                                f"Falling pack costs [S:{_SID_A}] combined with high operational "
                                f"reliability [S:{_SID_B}] position four-hour batteries as core grid assets."
                            ),
                            "targeted_edits": [],
                            "rubric_checks": [
                                {"rubric_id": "R1", "status": "satisfied", "note": "Covered"}
                            ],
                        },
                        tool_call_id="call_editor",
                    )
                ]
            )

        # Prompted structured outputs for Stages 1, 2, 3a, 3b
        if "[SCOUT OBSERVATIONS]" in user_blob:
            payload = {
                "report_language": "en",
                "topic_summary": "Utility-scale LFP battery storage costs and grid reliability",
                "dimensions": ["Cost Dynamics", "Grid Reliability"],
                "entity_hints": ["LFP"],
                "discovered_entities": ["LFP", "4-hour storage"],
                "initial_queries": [
                    {"query": "utility scale LFP battery cost 2025", "adapters": ["web"], "dimension": "Cost Dynamics"},
                    {"query": "battery storage peak availability 2025", "adapters": ["web"], "dimension": "Grid Reliability"},
                ],
                "rubric": {
                    "items": [
                        {
                            "rubric_id": "R1",
                            "kind": "explicit_constraint",
                            "requirement": "Compare cost and reliability metrics",
                        }
                    ]
                },
            }
            return ModelResponse(parts=[TextPart(json.dumps(payload))])

        if "fast orientation queries" in user_blob:
            payload = {
                "queries": [
                    {"query": "LFP battery cost 2025", "adapters": ["web"], "dimension": "Cost"}
                ]
            }
            return ModelResponse(parts=[TextPart(json.dumps(payload))])

        if "### Source [S:" in user_blob:
            sids = re.findall(r"### Source \[S:([0-9a-f]{12})\]", user_blob)
            cards = [
                {
                    "source_id": sid,
                    "relevance": "high",
                    "evidence_kind": "snippet",
                    "dimension_tags": ["Cost Dynamics" if sid == _SID_A else "Grid Reliability"],
                    "key_facts": [
                        "LFP costs dropped 18% to USD 115/kWh in 2025."
                        if sid == _SID_A
                        else "Peak availability reached 98.4%."
                    ],
                    "quantitative_metrics": ["USD 115/kWh" if sid == _SID_A else "98.4%"],
                }
                for sid in sids
            ]
            return ModelResponse(parts=[TextPart(json.dumps({"cards": cards}))])

        if "[COVERAGE MATRIX]" in user_blob or "[ROUND]" in user_blob or "is_sufficient" in str(info.instructions):
            return ModelResponse(
                parts=[
                    TextPart(
                        json.dumps(
                            {
                                "is_sufficient": True,
                                "missing_gaps": [],
                                "followup_queries": [],
                                "source_ids_to_fetch": [],
                                "hunter_targets": [],
                            }
                        )
                    )
                ]
            )

        if "[EVIDENCE CARD INVENTORY" in user_blob:
            payload = {
                "report_title": "Utility-Scale Battery Storage Outlook 2025",
                "global_conventions": ["Costs reported in 2025 USD/kWh."],
                "sections": [
                    {
                        "section_id": "sec_01",
                        "title": "Cost Dynamics",
                        "level": 2,
                        "reader_question": "How have LFP pack costs changed in 2025?",
                        "assigned_dimensions": ["Cost Dynamics"],
                        "assigned_rubric_ids": ["R1"],
                        "weight": 1.0,
                    },
                    {
                        "section_id": "sec_02",
                        "title": "Grid Reliability",
                        "level": 2,
                        "reader_question": "How reliable is four-hour storage during peak demand?",
                        "assigned_dimensions": ["Grid Reliability"],
                        "assigned_rubric_ids": ["R1"],
                        "weight": 1.0,
                    },
                ],
            }
            return ModelResponse(parts=[TextPart(json.dumps(payload))])

        if "[SECTIONS]" in user_blob and "[EVIDENCE CARDS" in user_blob:
            payload = {
                "assignments": [
                    {"source_id": _SID_A, "section_ids": ["sec_01", "sec_02"]},
                    {"source_id": _SID_B, "section_ids": ["sec_02", "sec_01"]},
                ]
            }
            return ModelResponse(parts=[TextPart(json.dumps(payload))])

        return ModelResponse(parts=[TextPart("{}")])

    return FunctionModel(_handler)


def test_all_bundled_prompts_load_cleanly() -> None:
    expected = {
        "editor",
        "evidence_allocate",
        "evidence_extract",
        "gap_check",
        "gap_hunter",
        "plan",
        "scout",
        "synthesize",
        "write_en",
        "write_seq_en",
        "write_seq_zh",
        "write_zh",
    }
    assert set(list_prompts()) == expected
    for name in expected:
        assert len(load_prompt(name)) > 80
    assert len(writer_system_prompt("en", sequential=True)) > 200
    assert len(writer_system_prompt("zh", sequential=True)) > 200


@pytest.mark.parametrize("write_mode", ["sequential", "parallel"])
async def test_full_five_stage_pipeline_mock(tmp_path: Path, write_mode: str) -> None:
    mock_model = _build_mock_model()
    cfg = InnoResearcherConfig(
        profile_name="mock_e2e",
        models=ModelsConfig(
            lead=RoleProfile(model="mock-lead", thinking_disabled=False, reasoning_effort=None),
            worker=RoleProfile(model="mock-worker", thinking_disabled=False, reasoning_effort=None),
        ),
        retrieval=RetrievalConfig(cache_mode="off"),
        evidence=EvidenceConfig(scout_enabled=True, max_rounds=1, fetch_strategy="none"),
        research=ResearchConfig(
            min_sections=2,
            max_sections=4,
            write_mode=write_mode,  # type: ignore[arg-type]
            writer_max_gap_searches=0,
        ),
    )
    runner = ResearchRunner(
        cfg,
        work_dir=tmp_path,
        model_overrides={"lead": mock_model, "worker": mock_model},
        offline_retriever=_MockRetriever(),
        fetcher=WebFetcher(strategy="none"),
    )
    req = RunRequest(
        query="Analyze 2025 utility-scale LFP battery storage costs and peak reliability.",
        task_id=f"mock_{write_mode}",
        depth="quick",
        resume=False,
    )
    result = await runner.run(req)
    assert result.status == "complete"
    assert Path(result.report_path).is_file()
    assert "# Utility-Scale Battery Storage Outlook 2025" in result.report_markdown
    assert "## Cost Dynamics" in result.report_markdown
    assert "## Grid Reliability" in result.report_markdown
    assert _URL_A in result.report_markdown and _URL_B in result.report_markdown
    assert result.metrics.citation_precision_structural == 1.0
    assert result.metrics.effective_unique_sources == 2
    assert result.metrics.no_internal_id_leak is True


def test_cli_doctor_offline_smoke(tmp_path: Path) -> None:
    runner = CliRunner()
    res = runner.invoke(
        cli_app,
        [
            "doctor",
            "--config",
            "configs/default.yaml",
            "--work-dir",
            str(tmp_path / "doc"),
            "--skip-live",
        ],
    )
    assert res.exit_code == 0, res.output
    assert "PASS" in res.output
