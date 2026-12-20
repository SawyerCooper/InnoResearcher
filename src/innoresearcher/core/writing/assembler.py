"""Outline-node-driven report body assembly and bodyless-heading hygiene."""

from __future__ import annotations

import re

from innoresearcher.core.writing.citations import strip_embedded_bibliography
from innoresearcher.core.writing.heading_levels import heading_marker

_HEADING_LINE_RE = re.compile(r"^(#{1,6})\s+\S")


def missing_writable_groups(
    outline_nodes: list[dict], group_bodies: dict[int, str]
) -> list[str]:
    """Return writable outline-node titles that have no completed body."""
    return [
        str(node.get("title") or node.get("group_index"))
        for node in outline_nodes
        if node.get("is_writable")
        and (
            node.get("group_index") is None
            or not str(group_bodies.get(int(node["group_index"]), "")).strip()
        )
    ]


def _has_writable_ancestor(node: dict, by_id: dict[str, dict]) -> bool:
    parent_id = node.get("parent_node_id")
    seen: set[str] = set()
    while parent_id is not None and parent_id not in seen:
        seen.add(parent_id)
        parent = by_id.get(parent_id)
        if parent is None:
            break
        if parent.get("group_index") is not None:
            return True
        parent_id = parent.get("parent_node_id")
    return False


class ReportAssembler:
    """Assemble the final report body from outline nodes and section drafts."""

    def assemble(self, outline_nodes: list[dict], group_bodies: dict[int, str]) -> str:
        by_id = {
            str(node.get("node_id")): node
            for node in outline_nodes
            if node.get("node_id") is not None
        }
        lines: list[str] = []
        for node in outline_nodes:
            level = node.get("level", 2)
            title = node.get("title", "")
            group_index = node.get("group_index")

            if group_index is None:
                if _has_writable_ancestor(node, by_id):
                    continue
                lines.append(f"{heading_marker(level)} {title}")
                lines.append("")
                continue

            body = strip_embedded_bibliography(group_bodies.get(group_index, ""))
            if body:
                lines.append(body)
                lines.append("")

        return "\n".join(lines).strip()


def assemble_report_body(
    outline_nodes: list[dict], group_bodies: dict[int, str]
) -> str:
    return ReportAssembler().assemble(outline_nodes, group_bodies)


def drop_bodyless_headings(markdown: str) -> tuple[str, list[str]]:
    """Remove heading lines that carry no prose and parent no deeper sub-heading."""

    def _level(line: str) -> int:
        match = _HEADING_LINE_RE.match(line.strip())
        assert match is not None
        return len(match.group(1))

    dropped: list[str] = []
    current = markdown
    while True:
        lines = current.splitlines()
        shell_idx: set[int] = set()
        for index, line in enumerate(lines):
            if not _HEADING_LINE_RE.match(line.strip()):
                continue
            cursor = index + 1
            while cursor < len(lines) and not lines[cursor].strip():
                cursor += 1
            if cursor >= len(lines) or not _HEADING_LINE_RE.match(lines[cursor].strip()):
                continue
            if _level(lines[cursor]) <= _level(line):
                shell_idx.add(index)
        if not shell_idx:
            break
        dropped.extend(lines[i].strip() for i in sorted(shell_idx))
        kept = [line for i, line in enumerate(lines) if i not in shell_idx]
        current = "\n".join(kept)
    current = re.sub(r"\n{3,}", "\n\n", current).strip()
    return current, dropped


def find_bodyless_headings(markdown: str) -> list[str]:
    """Return heading lines that carry no prose and parent no deeper sub-heading."""

    def _level(line: str) -> int:
        match = _HEADING_LINE_RE.match(line.strip())
        assert match is not None
        return len(match.group(1))

    shells: list[str] = []
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        if not _HEADING_LINE_RE.match(line.strip()):
            continue
        cursor = index + 1
        while cursor < len(lines) and not lines[cursor].strip():
            cursor += 1
        if cursor >= len(lines) or not _HEADING_LINE_RE.match(lines[cursor].strip()):
            continue
        if _level(lines[cursor]) <= _level(line):
            shells.append(line.strip())
    return shells


__all__ = [
    "ReportAssembler",
    "assemble_report_body",
    "drop_bodyless_headings",
    "find_bodyless_headings",
    "missing_writable_groups",
]
