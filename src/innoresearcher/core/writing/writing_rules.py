"""Concise, reader-oriented writing rules distilled for InnoResearcher."""

from __future__ import annotations

import json


def reasoning_rule(lang: str = "en") -> str:
    if lang == "zh":
        return (
            "根据已引用事实作出任务所需的比较与判断，并说明推理关系。"
            "纯粹综合已引用事实无需另找来源；新引入的因果或适用前提仍需证据支持。"
            "比较前核对对象、时间与单位；仅在可比时合并排序，未证实处保留分歧或给出条件化判断。"
        )
    return (
        "Draw the comparisons and judgments the task requires from cited facts, making reasoning clear. "
        "Synthesizing cited facts needs no extra source, but new causal claims or applicability premises "
        "require evidence. Align entities, periods, and units before aggregating; preserve disagreement "
        "or qualify conclusions where causes remain unproven."
    )


def writing_rules(lang: str = "en") -> str:
    if lang == "zh":
        return (
            "[写作原则]\n"
            "以读者问题为核心组织段落：每段首句直接给结论或前提，按机制、类别或分歧综合多源证据，避免逐卡流水账与套话。\n"
            "用简短段落与饱满加粗引导列表（`- **具体标签**：...`）或步骤交替排布，每条保留完整数据与推理。\n"
            "每个 `[S:<12hex>]` 支撑具体陈述及其对象、年份与单位；绝不输出裸 URL、内部编号或编造来源。\n"
            + reasoning_rule(lang)
            + "\n"
            "表格用于高密度多维对比：单位与周期放表头，单元格填硬数/实体或 `—`，前后正文提炼洞察而非复述表行，不另开重复免责备注列。"
        )
    return (
        "[WRITING RULES]\n"
        "Lead each paragraph with its core finding or premise, grouping multi-source evidence by mechanism, "
        "category, or tension instead of source-by-source card narration.\n"
        "Alternate crisp paragraphs with substantive bold-lead-in lists (`- **Specific label:** ...`) or "
        "numbered steps carrying full figures and reasoning.\n"
        "Ground every concrete claim, entity, period, and unit with `[S:<12hex>]`; never emit bare URLs, "
        "internal IDs, or invented sources.\n"
        + reasoning_rule(lang)
        + "\n"
        "Build atomic tables with units/periods in headers and compact figures/entities (`—` if absent) in "
        "cells; explain implications in surrounding prose instead of retelling rows or adding disclaimer columns."
    )


def format_rhetorical_brief(
    *,
    field_axis: str = "",
    tenor_profile: str = "",
    mode_genre: str = "",
) -> str:
    """Render an open-ended SFL register brief (Field, Tenor, Mode) for dynamic user prompts."""
    rows = [
        ("Field & Primary Axis", field_axis.strip()),
        ("Tenor & Reader Profile", tenor_profile.strip()),
        ("Mode & Deliverable Form", mode_genre.strip()),
    ]
    populated = [f"- {label}: {value}" for label, value in rows if value]
    if not populated:
        return ""
    return "[RHETORICAL BRIEF (open-ended register & scope contract)]\n" + "\n".join(populated)


def editorial_block(section: dict, lang: str = "en") -> str:
    view = section.get("editorial_guidance")
    if not view:
        return ""
    label = (
        "[本节表达指导]"
        if lang == "zh"
        else "[EDITORIAL GUIDANCE]"
    )
    return label + "\n" + json.dumps(view, ensure_ascii=False) + "\n"


def draft_review(section: dict, lang: str = "en") -> str:
    question = (section.get("editorial_guidance") or {}).get("section", {}).get(
        "reader_question"
    ) or section.get("writing_scope", "")
    if lang == "zh":
        return (
            f"[自检] 本节问题：{question}\n"
            "核对开篇是否直接回应问题；表格前后是否提供解读而非复述；合并重复背景与局限说明；"
            "检查所有对比数据的时间、单位、口径与引用一致性。"
        )
    return (
        f"[SELF-REVIEW] Section question: {question}\n"
        "Verify the opening answers the question directly, prose around tables adds interpretation rather "
        "than repeating rows, duplicate caveats are consolidated, and all comparisons match cited periods, "
        "units, and scopes."
    )


__all__ = [
    "draft_review",
    "editorial_block",
    "format_rhetorical_brief",
    "reasoning_rule",
    "writing_rules",
]
