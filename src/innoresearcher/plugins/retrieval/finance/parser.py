"""Canonical finance query and structured-parameter parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date
from typing import Any

from innoresearcher.plugins.retrieval.finance.models import (
    INSTRUMENTS,
    FinanceInstrument,
    ProviderBinding,
    _b,
)

_ISO_DATE_RE = re.compile(
    r"\b(19\d{2}|20\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])\b"
)
_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
_EXPLICIT_TICKER_RE = re.compile(
    r"(?:\bticker\s*[:=]\s*|\$)(\^?[A-Za-z][A-Za-z0-9.^=-]{0,14})\b", re.I
)


@dataclass(frozen=True, slots=True)
class ParsedFinanceQuery:
    instruments: tuple[FinanceInstrument, ...]
    start_date: str | None
    end_date: str | None
    interval: str
    # Canonical symbols recognized in the query text but dropped because they
    # exceeded max_symbols. Non-empty only when a query names more
    # instruments than the cap allows; surfaced as a diagnostic in
    # RetrievalResult.metadata rather than silently discarded.
    dropped_symbols: tuple[str, ...] = ()


def alias_matches(text: str, alias: str) -> bool:
    if any(ord(char) > 127 for char in alias):
        return alias in text
    normalized = re.escape(alias).replace(r"\ ", r"[\s_-]+")
    return re.search(rf"(?<![a-z0-9]){normalized}(?![a-z0-9])", text, re.I) is not None


def _dynamic_instrument(symbol: str) -> FinanceInstrument:
    """Build an ad hoc ``FinanceInstrument`` for a ticker not in ``INSTRUMENTS``.

    Shared by the ``$TICKER``/``ticker:XYZ`` free-text escape hatch (see
    ``parse_finance_query`` below) and the structured ``params.symbol`` path
    (see ``_parsed_query_from_params``) — both hand an arbitrary symbol here
    and get the same generic, keyless-first provider chain back. Works well
    for single stock/ETF tickers, which share the same symbol convention
    across these providers; it is a poor fit for named indices that need a
    different symbol per provider (that case should hit ``_lookup_known_instrument``
    or a future curated ``INSTRUMENTS`` entry instead).
    """
    ticker = symbol.upper()
    return FinanceInstrument(
        ticker,
        ticker,
        (ticker,),
        "market_data",
        "",
        bindings=(
            # Yahoo leads: it is the only provider here that accepts the whole
            # global ticker namespace (indices included) under one convention,
            # which is exactly what an uncurated symbol needs. The keyed
            # providers below only really work for US equities/ETFs, and their
            # symbol shape here is a guess (a caret index ticker 404s on them).
            _b("yahoo_chart", ticker),
            _b("yfinance", ticker),
            _b("stooq", ticker.lower()),
            _b("tiingo", ticker.lower()),
            _b("eodhd", f"{ticker}.US", note="free tier capped at ~1y history"),
            _b("alpha_vantage", ticker, "proxy", note="free tier capped at 25 req/day"),
        ),
    )


def _lookup_known_instrument(text: str) -> FinanceInstrument | None:
    """Exact (case-insensitive) match of a structured ``symbol``/``instrument``
    param against the curated ``INSTRUMENTS`` catalog.

    Deliberately exact, not substring/alias-fuzzy like ``alias_matches`` —
    ``params`` values come from the LLM as structured data, not free text, so
    there is no ambiguous surrounding sentence to disambiguate against. A hit
    here means the request reuses the already-verified, quality-ranked
    provider chain for that instrument instead of falling through to
    ``_dynamic_instrument``'s generic bindings.
    """
    needle = text.strip().casefold()
    if not needle:
        return None
    for instrument in INSTRUMENTS:
        if instrument.canonical_symbol.casefold() == needle:
            return instrument
        if any(alias.casefold() == needle for alias in instrument.aliases):
            return instrument
    # An adapter-local ticker hint may use a provider symbol instead of the
    # catalog ID. Resolve known binding symbols back to the curated instrument
    # so provider-specific index naming remains authoritative.
    for instrument in INSTRUMENTS:
        if any(binding.symbol.casefold() == needle for binding in instrument.bindings):
            return instrument
    return None


def _reorder_bindings_for_provider(
    bindings: tuple[ProviderBinding, ...], preferred_provider: str
) -> tuple[ProviderBinding, ...]:
    """Move bindings matching ``preferred_provider`` to the front, if any exist.

    Best-effort provider hint from ``params.get("provider")`` — an unknown or
    non-matching provider name is a no-op, never an error.
    """
    needle = preferred_provider.strip().casefold()
    if not needle:
        return bindings
    preferred = tuple(b for b in bindings if b.provider.casefold() == needle)
    if not preferred:
        return bindings
    rest = tuple(b for b in bindings if b.provider.casefold() != needle)
    return preferred + rest


def _parsed_query_from_params(
    params: dict[str, Any],
    query: str,
    default_lookback_years: int,
) -> ParsedFinanceQuery | None:
    """Build a ``ParsedFinanceQuery`` from adapter-local request metadata.

    This is only a fallback for entities absent from the canonical catalog.
    """
    symbol = str(params.get("symbol") or params.get("instrument") or "").strip()
    if not symbol:
        return None
    instrument = _lookup_known_instrument(symbol) or _dynamic_instrument(symbol)
    provider = str(params.get("provider") or "").strip()
    if provider:
        instrument = FinanceInstrument(
            instrument.canonical_symbol,
            instrument.name,
            instrument.aliases,
            instrument.asset_class,
            instrument.currency,
            instrument.exchange,
            bindings=_reorder_bindings_for_provider(instrument.bindings, provider),
        )
    start_date = str(params.get("start_date") or "").strip() or None
    end_date = str(params.get("end_date") or "").strip() or None
    if start_date is None and end_date is None:
        start_date, end_date = _parse_dates(
            query,
            default_lookback_years,
            default_start_date=str(params.get("default_start_date") or "").strip()
            or None,
            default_end_date=str(params.get("default_end_date") or "").strip() or None,
        )
    interval = str(params.get("interval") or "").strip() or _parse_interval(query)
    return ParsedFinanceQuery(
        instruments=(instrument,),
        start_date=start_date,
        end_date=end_date,
        interval=interval,
    )


def _apply_window_params(
    parsed: ParsedFinanceQuery,
    params: dict[str, Any],
) -> ParsedFinanceQuery:
    """Let an explicit params window win on the natural-language path too.

    ``_parsed_query_from_params`` bails out entirely when no symbol is given,
    so an LLM that names the instrument in prose but pins the window in params
    would otherwise have its dates silently replaced by the default lookback —
    yielding a series over a different period than the one requested, with no
    error to signal it.
    """
    start = str(params.get("start_date") or "").strip()
    end = str(params.get("end_date") or "").strip()
    interval = str(params.get("interval") or "").strip()
    if not (start or end or interval):
        return parsed
    return replace(
        parsed,
        start_date=start or parsed.start_date,
        end_date=end or parsed.end_date,
        interval=interval or parsed.interval,
    )


def _strip_first_alias(text: str, aliases: tuple[str, ...]) -> str:
    """Remove the matched instrument name before parsing date years."""

    for alias in sorted(aliases, key=len, reverse=True):
        if any(ord(char) > 127 for char in alias):
            if alias in text:
                return text.replace(alias, " ", 1)
            continue
        normalized = re.escape(alias).replace(r"\ ", r"[\s_-]+")
        pattern = rf"(?<![a-z0-9]){normalized}(?![a-z0-9])"
        if re.search(pattern, text, re.I):
            return re.sub(pattern, " ", text, count=1, flags=re.I)
    return text


def _parse_dates(
    query: str,
    default_lookback_years: int,
    *,
    default_start_date: str | None = None,
    default_end_date: str | None = None,
) -> tuple[str | None, str | None]:
    dates = [match.group(0).replace("/", "-") for match in _ISO_DATE_RE.finditer(query)]
    if len(dates) >= 2:
        return dates[0], dates[1]
    years = [int(match.group(1)) for match in _YEAR_RE.finditer(query)]
    if len(years) >= 2:
        return f"{min(years)}-01-01", f"{max(years)}-12-31"
    if len(years) == 1:
        return f"{years[0]}-01-01", None
    # The query text itself carries no date signal at all — e.g. a
    # methodology-only repair query ("ARFIMA Whittle estimator d parameter
    # 95% CI") that dr-parse stripped of its original study period. Prefer a
    # caller-supplied study-period window (derived from the research brief)
    # over "today minus N years", which silently retrieves the wrong decade
    # for a historical analysis.
    if default_start_date:
        return default_start_date, default_end_date
    if default_lookback_years > 0:
        return f"{date.today().year - default_lookback_years}-01-01", None
    return None, None


def _parse_interval(query: str) -> str:
    text = query.lower()
    if any(token in text for token in ("monthly", "1mo", "month")):
        return "1mo"
    if any(token in text for token in ("weekly", "1wk", "week")):
        return "1wk"
    if any(token in text for token in ("hourly", "intraday", "1h", "60m")):
        return "1h"
    return "1d"


def parse_finance_query(
    query: str,
    *,
    max_symbols: int = 25,
    default_lookback_years: int = 10,
    default_start_date: str | None = None,
    default_end_date: str | None = None,
) -> ParsedFinanceQuery:
    # Ticker hints are adapter-local fallback data, not entity names. Mask them
    # while resolving catalog entities so `Nasdaq 100 ticker:^IXIC` cannot make
    # the conflicting IXIC binding look like a second named instrument.
    text = _EXPLICIT_TICKER_RE.sub(" ", query).lower()
    matches: list[FinanceInstrument] = []
    seen: set[str] = set()
    for instrument in sorted(
        INSTRUMENTS,
        key=lambda item: max(len(alias) for alias in item.aliases),
        reverse=True,
    ):
        if any(alias_matches(text, alias.lower()) for alias in instrument.aliases):
            if instrument.canonical_symbol not in seen:
                matches.append(instrument)
                seen.add(instrument.canonical_symbol)
    # A catalog entity in the natural-language query is authoritative. A
    # conflicting ticker hint must not silently add a similar/wrong index.
    if not matches:
        for match in _EXPLICIT_TICKER_RE.finditer(query):
            ticker = match.group(1).upper()
            if ticker in seen:
                continue
            matches.append(_dynamic_instrument(ticker))
            seen.add(ticker)
    date_query = query
    for instrument in matches:
        date_query = _strip_first_alias(date_query, instrument.aliases)
    start, end = _parse_dates(
        date_query,
        default_lookback_years,
        default_start_date=default_start_date,
        default_end_date=default_end_date,
    )
    cap = max(1, max_symbols)
    dropped = tuple(instrument.canonical_symbol for instrument in matches[cap:])
    return ParsedFinanceQuery(
        instruments=tuple(matches[:cap]),
        start_date=start,
        end_date=end,
        interval=_parse_interval(query),
        dropped_symbols=dropped,
    )


__all__ = ["ParsedFinanceQuery", "alias_matches", "parse_finance_query"]
