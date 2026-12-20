"""Extensible strategy-driven deep research engine for InnoResearcher."""

from __future__ import annotations

from innoresearcher.research.runner import ResearchRunner
from innoresearcher.research.runtime import ResearchRuntime, ResearchStrategy, RunCancelledError
from innoresearcher.research.schemas import (
    CardAssignment,
    CardAssignmentBatch,
    DepthLevel,
    EvidenceAllocation,
    EvidenceCardBatch,
    EvidenceSummary,
    GapAssessment,
    GlobalEditPlan,
    PlannedQuery,
    ReportLang,
    ResearchPlan,
    RunRequest,
    RunResult,
    SectionSpec,
    SharedTopicOwnership,
    SynthesisBlueprint,
    TargetedEdit,
)
from innoresearcher.research.strategies.standard import StandardResearchStrategy

__all__ = [
    "CardAssignment",
    "CardAssignmentBatch",
    "DepthLevel",
    "EvidenceAllocation",
    "EvidenceCardBatch",
    "EvidenceSummary",
    "GapAssessment",
    "GlobalEditPlan",
    "PlannedQuery",
    "ReportLang",
    "ResearchPlan",
    "ResearchRunner",
    "ResearchRuntime",
    "ResearchStrategy",
    "RunCancelledError",
    "RunRequest",
    "RunResult",
    "SectionSpec",
    "SharedTopicOwnership",
    "StandardResearchStrategy",
    "SynthesisBlueprint",
    "TargetedEdit",
]
