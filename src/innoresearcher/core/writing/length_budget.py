"""Advisory length budget helpers for section planning and writing."""

from __future__ import annotations

from typing import Literal

LengthPolicy = Literal["soft_limit", "explicit_target", "disabled"]
FeedbackStage = Literal["edit", "review", "final"]

_RETENTION_ZH = (
    "保留必需内容、已论证的判断句（机制、对比结论、含义与引用数值同级）、"
    "支持引用及适用条件，先砍次要示例再砍判断"
)
_RETENTION_EN = (
    "retain required content, argued judgment sentences (mechanisms, comparison "
    "conclusions and implications rank equal with cited values), supporting "
    "citations and applicability conditions — cut secondary examples before "
    "judgments"
)


def resolve_length_policy(
    char_budget: int, policy: LengthPolicy | None = None
) -> LengthPolicy:
    if policy is not None:
        if policy not in ("soft_limit", "explicit_target", "disabled"):
            raise ValueError(f"Unknown writing length policy: {policy!r}")
        return policy
    return "soft_limit" if char_budget > 0 else "disabled"


def length_metrics(
    markdown: str, char_budget: int, *, policy: LengthPolicy | None = None
) -> dict:
    mode = resolve_length_policy(char_budget, policy)
    actual = len(markdown)
    upper = char_budget * 11 // 10
    result: dict = {
        "policy": mode,
        "actual_chars": actual,
        "allocated_chars": char_budget,
        "over_limit": actual > upper if mode != "disabled" else None,
        "excess_chars": max(0, actual - upper) if mode != "disabled" else None,
    }
    if mode == "explicit_target":
        lower = char_budget * 9 // 10
        result.update(
            target_lower_chars=lower,
            target_upper_chars=upper,
            target_position=(
                "below" if actual < lower else "above" if actual > upper else "within"
            ),
        )
    return result


def length_instruction(
    char_budget: int, lang: str = "en", *, policy: LengthPolicy | None = None
) -> str:
    mode = resolve_length_policy(char_budget, policy)
    if mode == "disabled":
        return ""
    if mode == "explicit_target":
        metrics = length_metrics("", char_budget, policy=mode)
        lower, upper = metrics["target_lower_chars"], metrics["target_upper_chars"]
        if lang == "zh":
            return (
                f"本节篇幅目标由用户明确要求分配：{char_budget:,} 字符；"
                f"近似指导区间 {lower:,}–{upper:,}（90%–110%）。"
                "按整节 Markdown 字符数统计，包含标题、表格和引用标记，不含最终书目。"
                f"超出区间需要压缩时，{_RETENTION_ZH}。"
            )
        return (
            f"Section target from explicit length requirement: {char_budget:,} chars; "
            f"approximate guidance band {lower:,}–{upper:,} (90%–110%). "
            "Count complete section Markdown excluding final bibliography. "
            f"When condensing from above the band, {_RETENTION_EN}."
        )
    if lang == "zh":
        return (
            f"本节建议软上限为 {char_budget:,} 字符（不含最终书目）。"
            "交付内容及必要论证完成后即可结束，实际篇幅可以低于预算。"
            f"超过上限时优先精简重复表达，{_RETENTION_ZH}。"
        )
    return (
        f"Suggested soft limit for this section: {char_budget:,} chars (excluding bibliography). "
        "Finish once core questions and necessary reasoning are complete; shorter is fine. "
        f"Above the limit, condense repetition first; {_RETENTION_EN}."
    )


def length_feedback(
    markdown: str,
    char_budget: int,
    *,
    policy: LengthPolicy | None = None,
    stage: FeedbackStage = "edit",
) -> str:
    metrics = length_metrics(markdown, char_budget, policy=policy)
    mode = metrics["policy"]
    if mode == "disabled":
        return ""
    actual = metrics["actual_chars"]
    if mode == "explicit_target":
        note = (
            f"Length: {actual:,} Markdown chars; explicit target {char_budget:,}; "
            f"approximate band {metrics['target_lower_chars']:,}–{metrics['target_upper_chars']:,}; "
            f"{metrics['target_position']} target band."
        )
    else:
        note = f"Length: {actual:,} Markdown chars; soft limit {char_budget:,}."
    if stage == "final":
        return note + " Saved as written; length does not reopen this section."
    if stage == "edit":
        return note
    if metrics["over_limit"]:
        return note + (
            f" Excess beyond the 10% tolerance: {metrics['excess_chars']:,} chars. "
            f"Condense repetition and secondary prose; {_RETENTION_EN}."
        )
    if mode == "explicit_target" and metrics["target_position"] == "below":
        return note + " Expand underexplained assigned points with supported reasoning."
    return note + " Finalize when core questions and necessary reasoning are complete."


__all__ = [
    "FeedbackStage",
    "LengthPolicy",
    "length_feedback",
    "length_instruction",
    "length_metrics",
    "resolve_length_policy",
]
