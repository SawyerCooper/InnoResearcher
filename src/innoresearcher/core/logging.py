"""Rollout-isolated diagnostic file logging backed by Loguru and ``contextvars``."""

from __future__ import annotations

import contextvars
import inspect
import logging
import re
import threading
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import FrameType
from typing import Any, Literal, cast

from loguru import logger

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

_VALID_LEVELS: frozenset[str] = frozenset({"DEBUG", "INFO", "WARNING", "ERROR"})
_MAX_INFO_CHARS = 500
_MAX_DEBUG_CHARS = 1200
_SKIP_FILES: frozenset[str] = frozenset(p for p in (logging.__file__, __file__) if p)

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._\-~+/]+=*"), r"\1[REDACTED]"),
    (
        re.compile(
            r"(?i)([?&](?:api[_-]?key|apikey|access[_-]?token|auth[_-]?token|token|secret|key)=)[^&\s'\"]+"
        ),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"(?i)\b((?:api[_-]?key|authorization|x-api-key)['\"]?\s*[:=]\s*['\"]?)(?!Bearer\b)[^\s'\",;}{]+"
        ),
        r"\1[REDACTED]",
    ),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"), "sk-[REDACTED]"),
)

_ACTIVE_RUN_ID: contextvars.ContextVar[str] = contextvars.ContextVar("innoresearcher_run_id", default="")
_SETUP_LOCK = threading.Lock()


class _InterceptHandler(logging.Handler):
    """Forward active-rollout stdlib logging records into Loguru without formatting braces."""

    def __init__(
        self,
        *,
        min_forward_level: int = logging.NOTSET,
        handler_level: int = logging.NOTSET,
        exclude_pkg: bool = False,
    ) -> None:
        super().__init__(level=handler_level)
        self._min_forward_level = min_forward_level
        self._exclude_pkg = exclude_pkg

    def emit(self, record: logging.LogRecord) -> None:
        if not _ACTIVE_RUN_ID.get() or record.levelno < self._min_forward_level:
            return
        if self._exclude_pkg and (
            record.name == "innoresearcher" or record.name.startswith("innoresearcher.")
        ):
            return
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        frame: FrameType | None = inspect.currentframe()
        depth = 0
        while frame is not None and frame.f_code.co_filename in _SKIP_FILES:
            frame = frame.f_back
            depth += 1
        logger.opt(depth=depth, exception=record.exc_info).log(level, "{}", record.getMessage())


@dataclass
class _BridgeState:
    pkg_handler: _InterceptHandler | None = None
    root_handler: _InterceptHandler | None = None
    pkg_level: int = logging.NOTSET
    pkg_propagate: bool = True
    root_level: int = logging.WARNING
    active_levels: dict[int, int] = field(default_factory=dict)


_BRIDGE = _BridgeState()


def current_run_id() -> str:
    """Return the active rollout ``run_id`` bound in the current async/thread context."""
    return _ACTIVE_RUN_ID.get()


def normalize_log_level(level: str) -> LogLevel:
    """Validate and uppercase a diagnostic file log level name."""
    cleaned = (level or "INFO").strip().upper()
    if cleaned not in _VALID_LEVELS:
        allowed = ", ".join(sorted(_VALID_LEVELS))
        raise ValueError(f"Unsupported log level {level!r}; expected one of: {allowed}")
    return cast(LogLevel, cleaned)


def redact_secrets(text: str) -> str:
    """Mask bearer tokens, API-key query parameters, auth assignments, and ``sk-*`` keys."""
    result = text or ""
    for pattern, replacement in _SECRET_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def sanitize_log_text(text: str, *, max_chars: int = _MAX_INFO_CHARS) -> str:
    """Collapse whitespace to a single line, redact secrets first, then truncate."""
    collapsed = " ".join(str(text or "").split())
    redacted = redact_secrets(collapsed)
    if len(redacted) <= max_chars:
        return redacted
    return redacted[: max(1, max_chars - 3)].rstrip() + "..."


def summarize_error(exc: BaseException, *, max_chars: int = 200) -> str:
    """Format an exception as a compact, single-line, secret-redacted summary."""
    detail = sanitize_log_text(str(exc), max_chars=max_chars)
    return f"{type(exc).__name__}: {detail}" if detail else type(exc).__name__


def silence_default_stderr() -> None:
    """Idempotently remove Loguru's built-in stderr handler (id 0) without touching custom sinks."""
    with _SETUP_LOCK:
        _silence_default_stderr_locked()


def _silence_default_stderr_locked() -> None:
    try:
        logger.remove(0)
    except ValueError:
        pass


def _attach_bridge_locked(sink_id: int, stdlib_level: int) -> None:
    first = not _BRIDGE.active_levels
    _BRIDGE.active_levels[sink_id] = stdlib_level
    pkg_logger = logging.getLogger("innoresearcher")
    root_logger = logging.getLogger()
    if first:
        _BRIDGE.pkg_level = pkg_logger.level
        _BRIDGE.pkg_propagate = pkg_logger.propagate
        _BRIDGE.root_level = root_logger.level
        _BRIDGE.pkg_handler = _InterceptHandler(
            min_forward_level=logging.NOTSET,
            handler_level=logging.NOTSET,
        )
        # Handler accepts WARNING+ so Python's logging.lastResort stays off stderr while
        # emit() forwards only ERROR+ from third-party libraries into run.log.
        _BRIDGE.root_handler = _InterceptHandler(
            min_forward_level=logging.ERROR,
            handler_level=logging.WARNING,
            exclude_pkg=True,
        )
        pkg_logger.addHandler(_BRIDGE.pkg_handler)
        pkg_logger.propagate = False
        root_logger.addHandler(_BRIDGE.root_handler)
        if root_logger.level > logging.ERROR:
            root_logger.setLevel(logging.ERROR)
    pkg_logger.setLevel(min(_BRIDGE.active_levels.values()))


def _detach_bridge_locked(sink_id: int) -> None:
    _BRIDGE.active_levels.pop(sink_id, None)
    pkg_logger = logging.getLogger("innoresearcher")
    if _BRIDGE.active_levels:
        pkg_logger.setLevel(min(_BRIDGE.active_levels.values()))
        return
    root_logger = logging.getLogger()
    if _BRIDGE.pkg_handler is not None:
        pkg_logger.removeHandler(_BRIDGE.pkg_handler)
        _BRIDGE.pkg_handler = None
    if _BRIDGE.root_handler is not None:
        root_logger.removeHandler(_BRIDGE.root_handler)
        _BRIDGE.root_handler = None
    pkg_logger.setLevel(_BRIDGE.pkg_level)
    pkg_logger.propagate = _BRIDGE.pkg_propagate
    root_logger.setLevel(_BRIDGE.root_level)


def _make_formatter(*, include_traceback: bool) -> Callable[[Any], str]:
    max_chars = _MAX_DEBUG_CHARS if include_traceback else _MAX_INFO_CHARS

    def _format(record: Any) -> str:
        ts = record["time"].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        level = f"{record['level'].name:<7}"
        rid = _ACTIVE_RUN_ID.get() or "-"
        name = str(record["name"] or "-").removeprefix("innoresearcher.")
        loc = f"{name}:{record['line']}"
        msg = sanitize_log_text(str(record["message"]), max_chars=max_chars)
        line = f"{ts} | {level} | {rid} | {loc} | {msg}\n"
        if include_traceback and record["exception"] is not None:
            exc_type, exc_val, exc_tb = record["exception"]
            tb_text = "".join(traceback.format_exception(exc_type, exc_val, exc_tb))
            line += redact_secrets(tb_text)
        return line.replace("{", "{{").replace("}", "}}")

    return _format


@contextmanager
def run_log_scope(
    log_path: str | Path,
    *,
    run_id: str,
    level: str = "INFO",
) -> Iterator[Path]:
    """Attach a ``run_id``-filtered file sink and ref-counted stdlib bridge for one rollout."""
    normalized = normalize_log_level(level)
    stdlib_level = int(getattr(logging, normalized))
    target = Path(log_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    def _match_run(_record: Any) -> bool:
        return _ACTIVE_RUN_ID.get() == run_id

    token = _ACTIVE_RUN_ID.set(run_id)
    sink_id: int | None = None
    try:
        with _SETUP_LOCK:
            _silence_default_stderr_locked()
            sink_id = logger.add(
                target,
                level=normalized,
                filter=_match_run,
                format=_make_formatter(include_traceback=(normalized == "DEBUG")),
                encoding="utf-8",
                mode="a",
                enqueue=False,
                backtrace=False,
                diagnose=False,
                catch=True,
            )
            _attach_bridge_locked(sink_id, stdlib_level)
        yield target
    finally:
        if sink_id is not None:
            with _SETUP_LOCK:
                _detach_bridge_locked(sink_id)
                try:
                    logger.remove(sink_id)
                except ValueError:
                    pass
        _ACTIVE_RUN_ID.reset(token)


__all__ = [
    "LogLevel",
    "current_run_id",
    "normalize_log_level",
    "redact_secrets",
    "run_log_scope",
    "sanitize_log_text",
    "silence_default_stderr",
    "summarize_error",
]
