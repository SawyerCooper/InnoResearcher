"""Deterministic, gap-free semantic chunks within one admitted source."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_BOUNDARY_PATTERNS = (
    re.compile(r"(?m)(?=^#{1,6}\s)"),
    re.compile(r"\n\s*\n"),
    re.compile(r"\n"),
    re.compile(r"(?<=[.!?。！？])\s+"),
)

TABLE_SUBCHUNK_MAX_ROWS = 25
_TABLE_SEPARATOR_RE = re.compile(r"^[\s:\-|—+]+$")
_CHUNK_ID_TAIL_RE = re.compile(r"^B(\d{4})-C(\d{4})$")


def _is_separator_row(line: str) -> bool:
    stripped = line.replace("|", "")
    return "-" in stripped and bool(_TABLE_SEPARATOR_RE.match(stripped))


@dataclass(frozen=True, slots=True)
class SourceTextChunk:
    """One exact interval of a source block submitted for extraction."""

    chunk_id: str
    block_number: int
    chunk_number: int
    start_char: int
    end_char: int
    text: str
    content_sha256: str


def build_chunk_id(raw_file: str, block_number: int, chunk_number: int) -> str:
    """Canonical globally-unique chunk id via the raw basename."""
    return f"{raw_file}#B{block_number:04d}-C{chunk_number:04d}"


def parse_chunk_id(chunk_id: str) -> tuple[str, int, int] | None:
    """Recover ``(raw_file, block_number, chunk_number)`` from a canonical id."""
    raw_file, sep, tail = chunk_id.rpartition("#")
    if not sep or not raw_file:
        return None
    match = _CHUNK_ID_TAIL_RE.match(tail)
    if match is None:
        return None
    return raw_file, int(match.group(1)), int(match.group(2))


def _semantic_end(text: str, start: int, hard_end: int, overlap: int) -> int:
    """Choose the latest useful Markdown/prose boundary without dropping text."""
    minimum = min(hard_end, start + max(overlap + 1, int((hard_end - start) * 0.6)))
    window = text[start:hard_end]
    for pattern in _BOUNDARY_PATTERNS:
        candidates = [
            start + match.end()
            for match in pattern.finditer(window)
            if start + match.end() >= minimum
        ]
        if candidates:
            return candidates[-1]
    return hard_end


def _is_pipe_line(line: str) -> bool:
    return line.lstrip().startswith("|")


def _split_dense_table(
    text: str, max_rows: int, max_chars: int
) -> list[tuple[str, int, int]] | None:
    """Re-split one table-dominated chunk at row boundaries, preserving headers."""
    lines = text.splitlines(keepends=True)
    offsets: list[int] = []
    position = 0
    for line in lines:
        offsets.append(position)
        position += len(line)

    non_empty = [index for index, line in enumerate(lines) if line.strip()]
    if not non_empty:
        return None
    pipe = [index for index in non_empty if _is_pipe_line(lines[index])]
    if len(pipe) <= max_rows or len(pipe) < len(non_empty) // 2:
        return None

    runs: list[list[int]] = []
    for index in pipe:
        if runs and index == runs[-1][-1] + 1:
            runs[-1].append(index)
        else:
            runs.append([index])

    pieces: list[tuple[str, int, int, int]] = []
    carried: list[int] = []
    cursor = 0
    for run in runs:
        carried.extend(range(cursor, run[0]))
        cursor = run[0]
        header: list[int] = []
        body = list(run)
        if len(run) > 1 and _is_separator_row(lines[run[1]]):
            header = [run[0], run[1]]
            body = run[2:]
            cursor = run[1] + 1
        elif _is_separator_row(lines[run[0]]):
            header = [run[0]]
            body = run[1:]
            cursor = run[0] + 1
        if not body:
            carried.extend(range(run[0], run[-1] + 1))
            cursor = run[-1] + 1
            continue
        first_piece_of_run = True
        for offset in range(0, len(body), max_rows):
            group = body[offset : offset + max_rows]
            cursor = group[-1] + 1
            piece_text = "".join(
                [lines[index] for index in carried]
                + [lines[index] for index in header]
                + [lines[index] for index in group]
            )
            if carried:
                owned_first = carried[0]
            elif header and first_piece_of_run:
                owned_first = header[0]
            else:
                owned_first = group[0]
            start = offsets[owned_first]
            end = offsets[group[-1]] + len(lines[group[-1]])
            pieces.append((piece_text, start, end, len(group)))
            carried = []
            first_piece_of_run = False
    if not pieces:
        return None
    last_text, last_start, last_end, last_rows = pieces[-1]
    pieces[-1] = (last_text + text[last_end:], last_start, len(text), last_rows)
    merged: list[tuple[str, int, int, int]] = []
    for piece_text, start, end, row_count in pieces:
        if merged:
            prior_text, prior_start, _, prior_rows = merged[-1]
            if (
                prior_rows + row_count <= max_rows
                and len(prior_text) + len(piece_text) <= max_chars
            ):
                merged[-1] = (
                    prior_text + piece_text,
                    prior_start,
                    end,
                    prior_rows + row_count,
                )
                continue
        merged.append((piece_text, start, end, row_count))
    return [(piece_text, start, end) for piece_text, start, end, _ in merged]


def split_source_text(
    text: str,
    *,
    raw_file: str,
    block_number: int,
    max_chars: int,
    overlap_chars: int,
) -> list[SourceTextChunk]:
    """Split one source into bounded, overlapping, semantically aligned intervals."""
    if not text:
        raise ValueError("source text must be non-empty")
    if block_number < 1:
        raise ValueError("block_number must be positive")
    if max_chars < 2_000:
        raise ValueError("source chunk max_chars must be at least 2000")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("source chunk overlap must be non-negative and below max_chars")

    intervals: list[tuple[int, int]] = []
    start = 0
    while start < len(text):
        hard_end = min(len(text), start + max_chars)
        end = (
            len(text)
            if hard_end == len(text)
            else _semantic_end(text, start, hard_end, overlap_chars)
        )
        if end <= start:
            end = hard_end
        intervals.append((start, end))
        if end == len(text):
            break
        start = end - overlap_chars

    chunks: list[SourceTextChunk] = []
    chunk_number = 0
    for start, end in intervals:
        content = text[start:end]
        pieces = _split_dense_table(content, TABLE_SUBCHUNK_MAX_ROWS, max_chars)
        if pieces is None:
            pieces = [(content, 0, len(content))]
        for piece_text, piece_start, piece_end in pieces:
            chunk_number += 1
            chunks.append(
                SourceTextChunk(
                    chunk_id=build_chunk_id(raw_file, block_number, chunk_number),
                    block_number=block_number,
                    chunk_number=chunk_number,
                    start_char=start + piece_start,
                    end_char=start + piece_end,
                    text=piece_text,
                    content_sha256=hashlib.sha256(piece_text.encode("utf-8")).hexdigest(),
                )
            )
    return chunks


__all__ = [
    "SourceTextChunk",
    "build_chunk_id",
    "parse_chunk_id",
    "split_source_text",
]
