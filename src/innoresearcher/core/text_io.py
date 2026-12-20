"""Encoding-safe atomic text, JSON, and JSONL file I/O."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def decode_bytes(data: bytes) -> str:
    """Decode bytes to str without raising on malformed web encodings."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        from charset_normalizer import from_bytes

        best = from_bytes(data).best()
        if best is not None and best.encoding:
            return data.decode(best.encoding, errors="replace")
    except Exception:  # noqa: BLE001
        pass
    return data.decode("utf-8", errors="replace")


def read_text_safe(path: str | Path) -> str:
    p = Path(path)
    if not p.is_file():
        return ""
    data = p.read_bytes()
    return decode_bytes(data) if data else ""


def read_json_safe(path: str | Path) -> dict[str, Any]:
    text = read_text_safe(path)
    if not text:
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def read_json_value_safe(path: str | Path, default: Any = None) -> Any:
    text = read_text_safe(path)
    if not text:
        return default
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return default


def atomic_write_text(path: str | Path, content: str) -> None:
    """Atomically replace a UTF-8 file using tempfile + fsync + os.replace."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=f".{destination.name}-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
            temp_path = Path(handle.name)
        os.replace(temp_path, destination)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def atomic_write_json(
    path: str | Path,
    payload: Any,
    *,
    sort_keys: bool = True,
    allow_nan: bool = False,
) -> None:
    atomic_write_text(
        path,
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=sort_keys,
            allow_nan=allow_nan,
        )
        + "\n",
    )


def append_jsonl(path: str | Path, record: dict[str, Any]) -> None:
    """Append one compact JSON object line safely."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    line = (
        json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
        + "\n"
    )
    with destination.open("a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    text = read_text_safe(path)
    if not text:
        return []
    rows: list[dict[str, Any]] = []
    for raw_line in text.split("\n"):
        stripped = raw_line.strip()
        if not stripped:
            continue
        try:
            item = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            rows.append(item)
    return rows


__all__ = [
    "append_jsonl",
    "atomic_write_json",
    "atomic_write_text",
    "decode_bytes",
    "read_json_safe",
    "read_json_value_safe",
    "read_jsonl",
    "read_text_safe",
]
