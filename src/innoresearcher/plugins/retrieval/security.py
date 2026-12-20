"""Security helpers shared by retrieval adapters and execution diagnostics."""
from __future__ import annotations

import re

_SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|apikey|api_token|token)(?:=|%3D|:\s*)[^&\s]+"
)
_AUTHORIZATION_RE = re.compile(
    r"(?i)authorization\s*:\s*(?:bearer\s+)?[^\s,;]+"
)


def scrub_secret(value: object) -> str:
    scrubbed = _AUTHORIZATION_RE.sub(
        "authorization=[REDACTED]",
        str(value or ""),
    )
    return _SECRET_RE.sub(r"\1=[REDACTED]", scrubbed)


__all__ = ["scrub_secret"]
