"""Markdown-backed, KV-Cache-friendly system prompt loader for InnoResearcher research agents.

All agent system prompts live as standalone ``.md`` files in this directory so
humans can read, diff, and tune them without escaping Python string literals.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

from innoresearcher.core.writing.writing_rules import writing_rules

PROMPTS_DIR = Path(__file__).resolve().parent
_PROMPT_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def list_prompts() -> tuple[str, ...]:
    """Return sorted names (without ``.md`` suffix) of all bundled Markdown prompts."""
    return tuple(sorted(path.stem for path in PROMPTS_DIR.glob("*.md")))


@cache
def load_prompt(name: str) -> str:
    """Load and cache a static Markdown system prompt by stem name."""
    if not _PROMPT_NAME_RE.fullmatch(name):
        raise ValueError(f"Invalid prompt name: {name!r}")
    path = PROMPTS_DIR / f"{name}.md"
    if not path.is_file():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


@cache
def writer_system_prompt(report_language: str, *, sequential: bool = False) -> str:
    """Return a strictly static, cacheable writer system prompt per report language."""
    lang = "zh" if report_language == "zh" else "en"
    stem = f"write_seq_{lang}" if sequential else f"write_{lang}"
    return f"{load_prompt(stem)}\n\n{writing_rules(lang)}"


__all__ = ["PROMPTS_DIR", "list_prompts", "load_prompt", "writer_system_prompt"]
