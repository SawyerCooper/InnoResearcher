"""URL safety, secret redaction, and compact metadata helpers."""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

USER_AGENT = "InnoResearcher-Retrieval/1.0"
_SECRET_QUERY_KEYS = frozenset(
    {
        "api_key",
        "apikey",
        "api-key",
        "key",
        "token",
        "access_token",
        "auth",
        "authorization",
    }
)
_SECRET_PATTERN = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|token|authorization|auth)"
    r"(\s*[:=]\s*)([^\s,;&]+)"
)
_BEARER_PATTERN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_PLACEHOLDERS = frozenset(
    {"", "none", "null", "changeme", "your-api-key", "your_api_key", "replace-me"}
)


def normalize_secret(value: Any) -> str:
    if value is None:
        return ""
    secret = str(value).strip()
    if secret.casefold() in _PLACEHOLDERS or secret.startswith("$"):
        return ""
    return secret


def sanitize_url(value: Any, *secrets: str) -> str:
    text = str(value or "").strip()
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[REDACTED]").replace(
                quote(secret, safe=""), "[REDACTED]"
            )
    try:
        parts = urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme.casefold() not in {"http", "https"} or not parts.hostname:
        return ""
    if parts.username is not None or parts.password is not None:
        netloc = parts.hostname
        if parts.port is not None:
            netloc = f"{netloc}:{parts.port}"
    else:
        netloc = parts.netloc
    query = urlencode(
        [
            (key, val)
            for key, val in parse_qsl(parts.query, keep_blank_values=True)
            if key.casefold() not in _SECRET_QUERY_KEYS
        ],
        doseq=True,
    )
    return urlunsplit(
        (parts.scheme.casefold(), netloc, parts.path, query, parts.fragment)
    )


def redact_text(value: Any, *secrets: str) -> str:
    text = str(value or "")
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[REDACTED]").replace(
                quote(secret, safe=""), "[REDACTED]"
            )
    text = _BEARER_PATTERN.sub("Bearer [REDACTED]", text)
    return _SECRET_PATTERN.sub(r"\1\2[REDACTED]", text)


def is_safe_public_url(value: Any, *, require_https: bool = True) -> bool:
    try:
        parts = urlsplit(str(value or "").strip())
        allowed_schemes = {"https"} if require_https else {"http", "https"}
        if parts.scheme.casefold() not in allowed_schemes:
            return False
        if (
            not parts.hostname
            or parts.username is not None
            or parts.password is not None
        ):
            return False
        hostname = parts.hostname.casefold().rstrip(".")
        if hostname == "localhost" or hostname.endswith((".localhost", ".local")):
            return False
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            return True
        return not (
            address.is_private
            or address.is_loopback
            or address.is_link_local
            or address.is_multicast
            or address.is_reserved
            or address.is_unspecified
        )
    except ValueError:
        return False


def clean_html(value: Any) -> str:
    import html

    text = html.unescape(str(value or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def compact_metadata(values: Mapping[str, Any], *secrets: str) -> dict[str, Any]:
    def clean(value: Any) -> Any:
        if isinstance(value, str):
            return redact_text(value, *secrets)
        if isinstance(value, Mapping):
            return {
                str(key): cleaned
                for key, item in value.items()
                if (cleaned := clean(item)) not in (None, "", [], {})
            }
        if isinstance(value, (list, tuple, set)):
            return [
                cleaned
                for item in value
                if (cleaned := clean(item)) not in (None, "", [], {})
            ]
        return value

    return {
        str(key): cleaned
        for key, value in values.items()
        if (cleaned := clean(value)) not in (None, "", [], {})
    }


__all__ = [
    "USER_AGENT",
    "clean_html",
    "compact_metadata",
    "is_safe_public_url",
    "normalize_secret",
    "redact_text",
    "sanitize_url",
]
