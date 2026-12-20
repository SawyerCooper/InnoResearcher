"""Composable stage implementations for InnoResearcher research strategies."""

from __future__ import annotations

from innoresearcher.research.stages.editor import apply_safe_targeted_edits, run_editor_stage
from innoresearcher.research.stages.evidence import run_evidence_stage
from innoresearcher.research.stages.evidence_allocate import run_allocate_stage
from innoresearcher.research.stages.plan import detect_default_language, run_plan_stage
from innoresearcher.research.stages.synthesize import (
    allocate_section_budgets,
    run_synthesize_stage,
)
from innoresearcher.research.stages.write import (
    build_section_user_prompt,
    run_write_stage,
    write_one_section,
)

__all__ = [
    "allocate_section_budgets",
    "apply_safe_targeted_edits",
    "build_section_user_prompt",
    "detect_default_language",
    "run_allocate_stage",
    "run_editor_stage",
    "run_evidence_stage",
    "run_plan_stage",
    "run_synthesize_stage",
    "run_write_stage",
    "write_one_section",
]
