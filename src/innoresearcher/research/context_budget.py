"""Language-aware dynamic context budgets and progressive evidence rendering."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any
from urllib.parse import urlsplit

from innoresearcher.config import RoleProfile
from innoresearcher.core.models import EvidenceCard
from innoresearcher.research.schemas import ResearchPlan

_RELEVANCE_RANK: dict[str, int] = {"high": 0, "medium": 1, "low": 2}


def chars_per_token(lang: str) -> float:
    """Return conservative chars/token ratio: 1.8 for 'zh', 3.2 otherwise."""
    return 1.8 if (lang or "").strip().lower().startswith("zh") else 3.2


def prompt_char_budget(
    profile: RoleProfile,
    *,
    share: float,
    lang: str = "en",
    floor_chars: int = 4_000,
) -> int:
    """Compute character budget from a model's net context window."""
    available_tokens = max(512, profile.max_context_tokens - profile.max_output_tokens)
    return max(floor_chars, int(available_tokens * share * chars_per_token(lang)))


def card_priority_key(card: EvidenceCard) -> tuple[int, int, int]:
    """Sort priority: relevance (high < medium < low), full_text < snippet, richness."""
    rel_rank = _RELEVANCE_RANK.get(card.relevance, 2)
    kind_rank = 0 if card.evidence_kind == "full_text" else 1
    richness = len(card.quantitative_metrics) + len(card.verbatim_anchors)
    return (rel_rank, kind_rank, -richness)


def format_explicit_constraints(plan: ResearchPlan) -> str:
    """Render explicit scope, source-type, unit, and focus constraints for evidence stages."""
    lines: list[str] = []
    if plan.brief.field_axis.strip():
        lines.append(f"- Focus Axis: {plan.brief.field_axis.strip()}")
    if plan.rubric.selection_needed and plan.rubric.selection_goal.strip():
        lines.append(f"- Selection Goal: {plan.rubric.selection_goal.strip()}")
    for item in plan.rubric.items:
        if item.kind != "explicit_constraint":
            continue
        hint = f" (Check: {item.check_hint.strip()})" if item.check_hint.strip() else ""
        lines.append(f"- [{item.rubric_id}] {item.requirement.strip()}{hint}")
    return "\n".join(lines)


def source_domain_label(url: str, adapter_id: str = "") -> str:
    """Return a URL-free host and adapter provenance tag for evidence appraisal."""
    host = (urlsplit(url or "").hostname or "").strip().lower()
    if host.startswith("www."):
        host = host[4:]
    adapter = (adapter_id or "").strip()
    if host and adapter:
        return f"{host} ({adapter})"
    return host or adapter or "unknown"


def partition_eligible_cards(
    cards: Sequence[EvidenceCard],
    *,
    min_floor: int = 12,
) -> tuple[list[EvidenceCard], list[EvidenceCard]]:
    """Separate high/medium cards from low-relevance noise, falling back cleanly when sparse."""
    eligible = [c for c in cards if c.relevance != "low"]
    demoted = [c for c in cards if c.relevance == "low"]
    if len(eligible) >= min_floor or not demoted:
        return eligible, demoted
    return list(cards), []


def _fit_compact_prefix(compact_lines: list[str], char_budget: int) -> str:
    total = len(compact_lines)
    kept: list[str] = []
    used = 0
    for idx, line in enumerate(compact_lines):
        sep = 1 if kept else 0
        remaining = total - (idx + 1)
        notice = f"... (+{remaining} lower-priority cards omitted due to context budget)"
        needed = used + sep + len(line) + (1 + len(notice) if remaining > 0 else 0)
        if needed > char_budget:
            break
        kept.append(line)
        used += sep + len(line)
    omitted = total - len(kept)
    if omitted <= 0:
        return "\n".join(kept)
    notice = f"... (+{omitted} lower-priority cards omitted due to context budget)"
    if not kept:
        return notice if len(notice) <= char_budget else notice[: max(0, char_budget)]
    return "\n".join([*kept, notice])


def _upgrade_compact_to_full(
    compact_lines: list[str],
    full_lines: list[str],
    char_budget: int,
) -> str:
    lines = list(compact_lines)
    total_len = sum(len(line) for line in lines) + max(0, len(lines) - 1)
    for idx, full_line in enumerate(full_lines):
        delta = len(full_line) - len(lines[idx])
        if total_len + delta <= char_budget:
            lines[idx] = full_line
            total_len += delta
    return "\n".join(lines)


def render_cards_progressive(
    cards: Sequence[EvidenceCard],
    *,
    full_fn: Callable[[EvidenceCard], str],
    compact_fn: Callable[[EvidenceCard], str],
    char_budget: int,
    empty_text: str = "(No evidence cards.)",
) -> str:
    """Render cards within *char_budget*, keeping 100% compact visibility before omission."""
    if not cards:
        return empty_text
    ordered = sorted(cards, key=card_priority_key)
    full_lines = [full_fn(card) for card in ordered]
    full_joined = "\n".join(full_lines)
    if len(full_joined) <= char_budget:
        return full_joined
    compact_lines = [compact_fn(card) for card in ordered]
    compact_joined = "\n".join(compact_lines)
    if len(compact_joined) > char_budget:
        return _fit_compact_prefix(compact_lines, char_budget)
    return _upgrade_compact_to_full(compact_lines, full_lines, char_budget)


def clip_head_tail(text: str, max_chars: int) -> str:
    """Preserve ~65% head and ~35% tail when *text* exceeds *max_chars*."""
    if max_chars <= 0:
        return ""
    if len(text) <= max_chars:
        return text
    max_marker = (
        f"\n\n[... {len(text)} chars omitted from middle due to context budget ...]\n\n"
    )
    if max_chars <= len(max_marker):
        return text[:max_chars]
    usable = max_chars - len(max_marker)
    head_len = int(usable * 0.65)
    tail_len = usable - head_len
    omitted = len(text) - head_len - tail_len
    marker = f"\n\n[... {omitted} chars omitted from middle due to context budget ...]\n\n"
    tail_part = text[-tail_len:] if tail_len > 0 else ""
    return f"{text[:head_len]}{marker}{tail_part}"


def _source_tag(card: EvidenceCard, full_text_ids: set[str] | None) -> str:
    if full_text_ids is None:
        return f"{card.relevance}/{card.evidence_kind}"
    return f"{card.relevance}/{'full_text' if card.source_id in full_text_ids else 'snippet_only'}"


def _domain_tag(card: EvidenceCard, citation_reg: dict[str, dict[str, Any]] | None) -> str:
    info = (citation_reg or {}).get(card.source_id, {})
    label = source_domain_label(str(info.get("url") or ""), str(info.get("adapter_id") or ""))
    return f" [{label}]" if label and label != "unknown" else ""


def format_card_brief(
    card: EvidenceCard, citation_reg: dict[str, dict[str, Any]] | None = None
) -> str:
    """Format a compact one-line summary of an uncited evidence card with source domain."""
    title = str((citation_reg or {}).get(card.source_id, {}).get("title") or "")[:60]
    facts = "; ".join(card.key_facts[:3])
    metrics = "; ".join(card.quantitative_metrics[:2])
    counter = "; ".join(card.counter_evidence[:1])
    head = f"- [S:{card.source_id}] ({card.relevance}/{card.evidence_kind}){_domain_tag(card, citation_reg)}"
    if title:
        head = f"{head} {title}"
    parts = [f"{head}: {facts}" if facts else head]
    if metrics:
        parts.append(f"Metrics: {metrics}")
    if counter:
        parts.append(f"Counter-evidence: {counter}")
    return " | ".join(parts)


def format_full_card(
    card: EvidenceCard,
    citation_reg: dict[str, dict[str, Any]],
    *,
    full_text_ids: set[str] | None = None,
) -> str:
    """Render a full multi-line evidence card with domain provenance, facts, metrics, and sparse counter-evidence."""
    title = str(citation_reg.get(card.source_id, {}).get("title") or "")[:70]
    facts = "; ".join(card.key_facts)
    metrics = "; ".join(card.quantitative_metrics)
    anchors = " | ".join(card.verbatim_anchors[:2])
    counter = "; ".join(card.counter_evidence)
    entry = (
        f"- [S:{card.source_id}] ({_source_tag(card, full_text_ids)})"
        f"{_domain_tag(card, citation_reg)} {title}\n  Facts: {facts}"
    )
    for suffix in (
        f"\n  Metrics: {metrics}" if metrics else "",
        f"\n  Verbatim Anchors: {anchors}" if anchors else "",
        f"\n  Counter-evidence: {counter}" if counter else "",
    ):
        entry += suffix
    return entry


def format_compact_card(
    card: EvidenceCard,
    citation_reg: dict[str, dict[str, Any]],
    *,
    full_text_ids: set[str] | None = None,
) -> str:
    """Render a compact one-line evidence card summary with domain provenance for tight budgets."""
    title = str(citation_reg.get(card.source_id, {}).get("title") or "")[:50]
    facts = "; ".join(card.key_facts[:2])[:180]
    metric = card.quantitative_metrics[0][:80] if card.quantitative_metrics else ""
    line = (
        f"- [S:{card.source_id}] ({_source_tag(card, full_text_ids)})"
        f"{_domain_tag(card, citation_reg)} {title} | {facts}"
    )
    if metric:
        line += f" | {metric}"
    return line


def render_partitioned_cards(
    primary_cards: list[EvidenceCard],
    supporting_cards: list[EvidenceCard],
    citation_reg: dict[str, dict[str, Any]],
    *,
    char_budget: int,
    full_text_ids: set[str] | None = None,
) -> list[str]:
    """Render primary and cross-section supporting card blocks within ``char_budget``."""
    full_fn = lambda c: format_full_card(c, citation_reg, full_text_ids=full_text_ids)  # noqa: E731
    compact_fn = lambda c: format_compact_card(c, citation_reg, full_text_ids=full_text_ids)  # noqa: E731
    empty_primary = (
        "(Cross-section synthesis section: synthesize comparative takeaways, trade-offs, and verdicts "
        "from the supporting cards below without re-explaining background already covered in lead sections.)"
    )
    primary_text = render_cards_progressive(
        primary_cards, full_fn=full_fn, compact_fn=compact_fn, char_budget=char_budget, empty_text=empty_primary
    )
    primary_block = f"[PRIMARY EVIDENCE CARDS ({len(primary_cards)} assigned)]\n{primary_text}"
    blocks = [primary_block]
    if supporting_cards:
        sup_budget = max(1_500, char_budget - len(primary_block))
        sup_text = render_cards_progressive(
            supporting_cards, full_fn=full_fn, compact_fn=compact_fn, char_budget=sup_budget, empty_text=""
        )
        if sup_text:
            blocks.append(f"[CROSS-SECTION SUPPORTING CARDS ({len(supporting_cards)} shared)]\n{sup_text}")
    return blocks


__all__ = [
    "card_priority_key",
    "chars_per_token",
    "clip_head_tail",
    "format_card_brief",
    "format_compact_card",
    "format_explicit_constraints",
    "format_full_card",
    "partition_eligible_cards",
    "prompt_char_budget",
    "render_cards_progressive",
    "render_partitioned_cards",
    "source_domain_label",
]
