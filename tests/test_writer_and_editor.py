"""Tests for sequential rolling-manuscript writing helpers and citation-safe diff patches."""

from __future__ import annotations

from innoresearcher.core.models import EvidenceCard
from innoresearcher.research.schemas import EvidenceAllocation, SectionSpec, TargetedEdit
from innoresearcher.research.stages.editor_patch import apply_safe_targeted_edits
from innoresearcher.research.stages.write_sequential import (
    collect_cited_families,
    filter_delta_supporting_cards,
    format_prior_manuscript,
    partition_cards_for_section,
    run_sections_sequential,
)


def _sec(sid: str, title: str) -> SectionSpec:
    return SectionSpec(
        section_id=sid,
        title=title,
        reader_question=f"What does {title} establish?",
    )


def test_sequential_card_partition_and_delta_filter() -> None:
    s1 = _sec("sec_01", "Market Baseline")
    cards = [
        EvidenceCard(source_id="111111111111", relevance="high", key_facts=["Fact 1"]),
        EvidenceCard(source_id="222222222222", relevance="medium", key_facts=["Fact 2"]),
        EvidenceCard(source_id="333333333333", relevance="medium", key_facts=["Fact 3"]),
    ]
    alloc = EvidenceAllocation(
        primary_by_section={"sec_01": ["111111111111"]},
        supporting_by_section={"sec_01": ["222222222222", "333333333333"]},
    )
    reg = {
        "111111111111": {"source_family_id": "fam_a"},
        "222222222222": {"source_family_id": "fam_b"},
        "333333333333": {"source_family_id": "fam_c"},
    }
    primary, supporting = partition_cards_for_section(s1, cards, alloc)
    assert [c.source_id for c in primary] == ["111111111111"]
    assert [c.source_id for c in supporting] == ["222222222222", "333333333333"]

    delta = filter_delta_supporting_cards(
        supporting, prior_cited_families=frozenset({"fam_b"}), citation_reg=reg
    )
    assert [c.source_id for c in delta] == ["333333333333"]


async def test_run_sections_sequential_rolls_manuscript_and_families() -> None:
    sections = [_sec("sec_01", "Part One"), _sec("sec_02", "Part Two")]
    reg = {
        "aaaaaaaaaaaa": {"source_family_id": "fam_1"},
        "bbbbbbbbbbbb": {"source_family_id": "fam_2"},
    }
    seen_priors: list[tuple[str, str, frozenset[str]]] = []

    async def _write(
        sec: SectionSpec,
        prior: str,
        fams: frozenset[str],
        _reg: dict[str, dict[str, str]],
    ) -> tuple[str, str]:
        seen_priors.append((sec.section_id, prior, fams))
        if sec.section_id == "sec_01":
            return sec.section_id, "## Part One\n\nBaseline finding [S:aaaaaaaaaaaa]."
        return sec.section_id, "## Part Two\n\nFollow-up analysis [S:bbbbbbbbbbbb]."

    pairs = await run_sections_sequential(
        sections,
        citation_reg_fn=lambda: reg,
        prior_char_budget=4000,
        write_section_fn=_write,
    )
    assert len(pairs) == 2
    assert seen_priors[0][1] == ""
    assert "Baseline finding [S:aaaaaaaaaaaa]." in seen_priors[1][1]
    assert "fam_1" in seen_priors[1][2]
    assert collect_cited_families(pairs[1][1], reg) == {"fam_2"}

    compact = format_prior_manuscript([(sections[0], pairs[0][1])], max_chars=200)
    assert "Part One" in compact


def test_editor_patch_preserves_unique_citations() -> None:
    body = (
        "## Findings\n\n"
        "Alpha grew by 12% in 2025 [S:111111111111].\n\n"
        "Beta reduced latency by 30% [S:222222222222].\n"
    )
    allowed = {"111111111111", "222222222222"}
    edits = [
        TargetedEdit(
            section_hint="Findings",
            reason="Polish wording while retaining citation",
            old_text="Alpha grew by 12% in 2025 [S:111111111111].",
            new_text="Alpha expanded 12% in 2025 [S:111111111111].",
        ),
        TargetedEdit(
            section_hint="Findings",
            reason="Attempted edit dropping unique citation must be rejected",
            old_text="Beta reduced latency by 30% [S:222222222222].",
            new_text="Beta reduced latency significantly.",
        ),
    ]
    patched, audit = apply_safe_targeted_edits(body, edits, allowed_source_ids=allowed)
    assert "Alpha expanded 12% in 2025 [S:111111111111]." in patched
    assert "Beta reduced latency by 30% [S:222222222222]." in patched
    assert audit[0]["status"] == "applied"
    assert audit[1]["status"] == "rejected"
