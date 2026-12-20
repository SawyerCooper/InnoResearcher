"""Finance retrieval adapter and capability registration."""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterable
from datetime import datetime
from typing import Any

import httpx

from innoresearcher.plugins.retrieval.adapters.base import BaseRetrievalAdapter
from innoresearcher.plugins.retrieval.adapters.http_security import USER_AGENT
from innoresearcher.plugins.retrieval.finance.models import (
    INSTRUMENTS,
    FinanceInstrument,
    ProviderBinding,
)
from innoresearcher.plugins.retrieval.finance.parser import (
    ParsedFinanceQuery,
    _apply_window_params,
    _parsed_query_from_params,
    parse_finance_query,
)
from innoresearcher.plugins.retrieval.finance.providers import (
    FinanceProvider,
    FinanceProviderContext,
    build_providers,
)
from innoresearcher.plugins.retrieval.http_transport import (
    HttpTransport,
    is_retryable_transport_error,
)
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    RetrievalResult,
    SourceIdentity,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry
from innoresearcher.plugins.retrieval.security import scrub_secret


def _truthy(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().casefold() in {"true", "1", "yes", "y"}
    return bool(value)


def _coverage_ratio(
    rows: list[dict[str, Any]],
    requested_start: str | None,
    requested_end: str | None,
) -> float:
    if not rows:
        return 0.0
    if not requested_start or not requested_end:
        return 1.0
    try:
        wanted_start = datetime.fromisoformat(requested_start).date()
        wanted_end = datetime.fromisoformat(requested_end).date()
        actual_start = datetime.fromisoformat(str(rows[0]["date"])[:10]).date()
        actual_end = datetime.fromisoformat(str(rows[-1]["date"])[:10]).date()
    except (KeyError, TypeError, ValueError):
        return 0.0
    requested_days = max((wanted_end - wanted_start).days, 1)
    overlap_start = max(wanted_start, actual_start)
    overlap_end = min(wanted_end, actual_end)
    return min(max((overlap_end - overlap_start).days / requested_days, 0.0), 1.0)


class FinanceAdapter(BaseRetrievalAdapter):
    adapter_id = "finance"
    source_type = SourceType.FINANCE
    default_endpoint = "https://stooq.com/"

    def can_handle(
        self,
        search_check: dict[str, Any],
        search_query: dict[str, Any],
    ) -> float:
        query_text = str(search_query.get("text") or "")
        text = " ".join(
            [
                str(search_check.get("question") or ""),
                " ".join(
                    str(value)
                    for value in (row["statement"] for row in search_check.get("evidence_conditions", []))
                ),
                query_text,
            ]
        )
        query_lower = query_text.casefold()
        data_cues = (
            "price",
            "close",
            "open",
            "high",
            "low",
            "ohlc",
            "return",
            "daily",
            "weekly",
            "monthly",
            "time series",
            "historical",
            "date range",
            "observations",
            "csv",
            "价格",
            "收盘价",
            "开盘价",
            "最高价",
            "最低价",
            "收益率",
            "日频",
            "周频",
            "月频",
            "时间序列",
            "历史行情",
            "日期范围",
        )
        narrative_cues = (
            "why",
            "explain",
            "mechanism",
            "interpretation",
            "literature",
            "study",
            "methodology",
            "context",
            "driver",
            "cause",
            "relationship",
            "为什么",
            "解释",
            "机制",
            "文献",
            "研究",
            "方法",
            "背景",
            "原因",
            "关系",
        )
        # Repair queries express the unresolved semantic gap. If the query is
        # explicitly asking for explanatory text rather than observations, an
        # instrument mention alone must not hijack routing back to a price API.
        if any(cue in query_lower for cue in narrative_cues) and not any(
            cue in query_lower for cue in data_cues
        ):
            return 0.0
        parsed = parse_finance_query(text, max_symbols=8)
        if parsed.instruments and any(cue in text.casefold() for cue in data_cues):
            return 0.99
        return 0.0

    def __init__(
        self,
        *,
        fred_api_key: str = "",
        nasdaq_data_link_api_key: str = "",
        tiingo_api_key: str = "",
        eodhd_api_key: str = "",
        twelve_data_api_key: str = "",
        alpha_vantage_api_key: str = "",
        max_rows: int = 10_000,
        proxy: str = "",
        client: httpx.Client | None = None,
        transport: HttpTransport | None = None,
        providers: Iterable[FinanceProvider] | None = None,
        timeout: float = 20.0,
        max_retries: int = 1,
        retry_base_delay: float = 0.25,
        sleep: Callable[[float], None] = time.sleep,
        **kwargs: Any,
    ) -> None:
        del kwargs
        if client is not None and transport is not None:
            raise ValueError("pass client or transport, not both")
        if proxy and client is None and transport is None:
            client = httpx.Client(
                headers={"User-Agent": USER_AGENT},
                follow_redirects=False,
                proxy=proxy,
            )
        self.transport = transport or HttpTransport(
            client=client,
            timeout=timeout,
            max_retries=max_retries,
            retry_base_delay=retry_base_delay,
            sleep=sleep,
            context_name=self.adapter_id,
        )
        self._client = self.transport.client
        self.max_rows = max(1, int(max_rows))
        self.provider_context = FinanceProviderContext(
            transport=self.transport,
            max_rows=self.max_rows,
            fred_api_key=fred_api_key or "",
            nasdaq_data_link_api_key=nasdaq_data_link_api_key or "",
            tiingo_api_key=tiingo_api_key or "",
            eodhd_api_key=eodhd_api_key or "",
            twelve_data_api_key=twelve_data_api_key or "",
            alpha_vantage_api_key=alpha_vantage_api_key or "",
        )
        self.providers = build_providers(providers)

    def retrieve(self, request: RetrievalRequest) -> RetrievalResult:
        """Apply the request budget before running provider-owned retrieval."""

        try:
            with self.transport.request_scope(request.timeout_seconds):
                return self._retrieve(request)
        except httpx.TimeoutException as exc:
            return RetrievalResult(
                request_id=request.request_id,
                success=False,
                retry_action="retry_same_input",
                errors=[scrub_secret(str(exc)) or "finance retrieval timed out"],
            )

    def _retrieve(self, request: RetrievalRequest) -> RetrievalResult:
        default_lookback_years = int(request.metadata.get("default_lookback_years", 10))
        default_start_date = (
            str(request.metadata.get("default_start_date") or "").strip() or None
        )
        default_end_date = (
            str(request.metadata.get("default_end_date") or "").strip() or None
        )
        canonical = _apply_window_params(
            parse_finance_query(
                request.query,
                max_symbols=int(request.metadata.get("max_symbols", 25)),
                default_lookback_years=default_lookback_years,
                default_start_date=default_start_date,
                default_end_date=default_end_date,
            ),
            request.metadata,
        )
        # A known entity always wins over an explicit conflicting symbol. Only
        # entities not resolved by the canonical catalog may use adapter-local
        # symbol metadata.
        parsed = (
            canonical
            if canonical.instruments
            else (
                _parsed_query_from_params(
                    request.metadata, request.query, default_lookback_years
                )
                or canonical
            )
        )
        if not parsed.instruments:
            return RetrievalResult(
                request_id=request.request_id,
                success=False,
                errors=["No supported instrument or explicit ticker was found"],
            )

        allow_proxy = _truthy(request.metadata.get("allow_proxy", False))
        min_coverage = float(request.metadata.get("min_coverage_ratio", 0.9))
        cross_validate = _truthy(request.metadata.get("cross_validate", False))
        max_attempts = max(1, int(request.metadata.get("max_provider_attempts", 4)))
        items: list[RetrievalItem] = []
        completed_normally = False
        retryable_failure = False
        diagnostics: list[dict[str, Any]] = []
        if parsed.dropped_symbols:
            diagnostics.append(
                {
                    "canonical_symbol": ", ".join(parsed.dropped_symbols),
                    "provider": "",
                    "provider_symbol": "",
                    "quality": "",
                    "status": "truncated",
                    "problem": (
                        f"query named more instruments than max_symbols allows; "
                        f"dropped {len(parsed.dropped_symbols)} without attempting retrieval"
                    ),
                    "row_count": 0,
                    "coverage_ratio": 0.0,
                }
            )

        for instrument in parsed.instruments:
            accepted = 0
            attempted = 0
            bindings = sorted(
                instrument.bindings, key=lambda binding: binding.quality != "exact"
            )
            for binding in bindings:
                if attempted >= max_attempts:
                    break
                if binding.quality == "proxy" and not allow_proxy:
                    diagnostics.append(
                        self._diagnostic(
                            instrument,
                            binding,
                            "skipped",
                            "proxy source is disabled",
                        )
                    )
                    continue
                if parsed.interval == "1h" and binding.provider in {
                    "fred",
                    "stooq",
                    "nasdaq_data_link",
                    "tiingo",
                    "eodhd",
                    "twelvedata",
                    "alpha_vantage",
                    "lbma",
                }:
                    diagnostics.append(
                        self._diagnostic(
                            instrument,
                            binding,
                            "skipped",
                            f"{parsed.interval} frequency is unsupported by this provider",
                        )
                    )
                    continue
                attempted += 1
                try:
                    rows, source_url = self._fetch(binding, parsed)
                except (
                    Exception
                ) as exc:  # executor records adapter-level fatal failures
                    retryable_failure |= is_retryable_transport_error(exc)
                    diagnostics.append(
                        self._diagnostic(
                            instrument,
                            binding,
                            "error",
                            self._problem_for_exception(exc),
                        )
                    )
                    continue
                completed_normally = True
                if not rows:
                    diagnostics.append(
                        self._diagnostic(
                            instrument,
                            binding,
                            "empty",
                            "provider returned no rows",
                        )
                    )
                    continue
                ratio = _coverage_ratio(rows, parsed.start_date, parsed.end_date)
                if ratio < min_coverage:
                    diagnostics.append(
                        self._diagnostic(
                            instrument,
                            binding,
                            "rejected",
                            f"coverage={ratio:.3f}, required={min_coverage:.3f}",
                            len(rows),
                            ratio,
                        )
                    )
                    continue
                diagnostics.append(
                    self._diagnostic(
                        instrument,
                        binding,
                        "success",
                        "",
                        row_count=len(rows),
                        coverage_ratio=ratio,
                    )
                )
                items.append(
                    self._series_item(
                        instrument,
                        binding,
                        rows,
                        source_url,
                        parsed,
                        ratio,
                    )
                )
                accepted += 1
                if not cross_validate or accepted >= 2:
                    break

        items = items[: request.limit]
        requested_instruments = [
            instrument.canonical_symbol for instrument in parsed.instruments
        ]
        successful_instruments = sorted(
            {str(item.metadata.get("canonical_symbol")) for item in items}
        )
        return RetrievalResult(
            request_id=request.request_id,
            items=items,
            success=completed_normally,
            retry_action="retry_same_input"
            if retryable_failure and not completed_normally
            else "stop",
            errors=[]
            if completed_normally
            else ["No finance provider completed normally"],
            metadata={
                "provider_attempts": diagnostics,
                "requested_instruments": requested_instruments,
                "successful_instruments": successful_instruments,
                "missing_instruments": sorted(
                    set(requested_instruments) - set(successful_instruments)
                ),
                "truncated_instruments": list(parsed.dropped_symbols),
                "start_date": parsed.start_date,
                "end_date": parsed.end_date,
                "interval": parsed.interval,
            },
        )

    @staticmethod
    def _diagnostic(
        instrument: FinanceInstrument,
        binding: ProviderBinding,
        status: str,
        problem: str = "",
        row_count: int = 0,
        coverage_ratio: float = 0.0,
    ) -> dict[str, Any]:
        return {
            "canonical_symbol": instrument.canonical_symbol,
            "provider": binding.provider,
            "provider_symbol": binding.symbol,
            "quality": binding.quality,
            "status": status,
            "problem": scrub_secret(problem)[:500],
            "row_count": row_count,
            "coverage_ratio": round(coverage_ratio, 6),
        }

    @staticmethod
    def _problem_for_exception(exc: Exception) -> str:
        text = str(exc).lower()
        if "not configured" in text:
            return "provider API key is not configured"
        if "429" in text:
            return "provider rate limit was reached"
        if "401" in text or "403" in text:
            return "provider authentication failed"
        if "404" in text:
            return "provider did not recognize the instrument symbol"
        if "timeout" in text or "network" in text:
            return "provider request failed because of a transient network error"
        return scrub_secret(str(exc))[:500] or "provider request failed"

    def _request(self, method: str, url: str, **kwargs: Any):
        """Compatibility delegate while provider tests migrate."""
        return self.provider_context.request(method, url, **kwargs)

    def _fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
    ) -> tuple[list[dict[str, Any]], str]:
        provider = self.providers.get(binding.provider)
        if provider is None:
            raise RuntimeError(f"Unsupported finance provider: {binding.provider}")
        return provider.fetch(binding, query, self.provider_context)

    def close(self) -> None:
        self.transport.close()

    @staticmethod
    def _series_item(
        instrument: FinanceInstrument,
        binding: ProviderBinding,
        rows: list[dict[str, Any]],
        source_url: str,
        query: ParsedFinanceQuery,
        coverage_ratio: float,
    ) -> RetrievalItem:
        first_date = str(rows[0].get("date") or "")
        last_date = str(rows[-1].get("date") or "")
        title = f"{instrument.name}: {first_date} to {last_date}"
        return RetrievalItem(
            title=title,
            url=source_url,
            content=(
                f"{len(rows)} {query.interval} observations from {binding.provider}; "
                f"quality={binding.quality}; coverage={coverage_ratio:.1%}"
            ),
            source_type=SourceType.FINANCE,
            # A successful finance series is simultaneously a finance item, a
            # market_data series, and a structured_data table; declaring all
            # three aligns item evidence with the adapter capability so the
            # mechanical coverage analyzer no longer reports phantom gaps for
            # market_data/structured_data that this item actually satisfies.
            evidence_types=[
                SourceType.FINANCE,
                SourceType.MARKET_DATA,
                SourceType.STRUCTURED_DATA,
            ],
            source_identity=SourceIdentity(
                url=source_url,
                title=title,
                external_id=(
                    f"finance:{instrument.canonical_symbol}:{binding.provider}:"
                    f"{first_date}:{last_date}"
                ),
                source_type=SourceType.FINANCE,
            ),
            metadata={
                "adapter_id": "finance",
                "canonical_symbol": instrument.canonical_symbol,
                "provider": binding.provider,
                "provider_symbol": binding.symbol,
                "quality": binding.quality,
                "quality_note": binding.note,
                "frequency": binding.frequency,
                "interval": query.interval,
                "asset_class": instrument.asset_class,
                "currency": instrument.currency,
                "exchange": instrument.exchange,
                "start_date": first_date,
                "end_date": last_date,
                "row_count": len(rows),
                "coverage_ratio": coverage_ratio,
                # Provider-native rows materialize as a CSV DataAsset
                # so dr-analyze can compute on them (fractional-d, ratios, ...).
                "structured_records": rows,
                "structured_label": title,
                "structured_data_type": "series",
                # Signal to dr-search dispatch: persist these records as a
                # sandbox-readable DataAsset sidecar, not only inline evidence.
                "materialize_as_asset": True,
            },
        )


def register_finance_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    values = settings or {}
    registry.register(
        RetrievalCapabilities(
            adapter_id="finance",
            cost_tier="free",
            purpose=(
                "Structured historical price/return time-series retrieval for a "
                "named financial instrument (equity index, stock, FX pair, "
                "commodity, etc.) over a date range."
            ),
            boundary=(
                "Returns numeric observations only. Naming an instrument does not "
                "by itself mean this adapter should be selected — a query asking "
                "for explanation, mechanism, or methodology about that instrument "
                "is a narrative request even if it names a ticker. The instrument "
                "and date range are parsed from the query text itself, so they "
                "must appear verbatim (common names, tickers, and Chinese aliases "
                "are all recognized)."
            ),
            best_for=[
                "daily/weekly/monthly price, return, or OHLC series for a named instrument",
                "a specific date range of historical market observations",
            ],
            not_for=[
                "why/how/mechanism explanations, even about a named instrument",
                "methodological or literature-review content",
            ],
        ),
        lambda: FinanceAdapter(
            fred_api_key=str(
                values.get("fred_api_key") or os.environ.get("FRED_API_KEY") or ""
            ),
            nasdaq_data_link_api_key=str(
                values.get("nasdaq_data_link_api_key")
                or os.environ.get("NASDAQ_DATA_LINK_API_KEY")
                or ""
            ),
            tiingo_api_key=str(
                values.get("tiingo_api_key") or os.environ.get("TIINGO_API_KEY") or ""
            ),
            eodhd_api_key=str(
                values.get("eodhd_api_key") or os.environ.get("EODHD_API_KEY") or ""
            ),
            twelve_data_api_key=str(
                values.get("twelve_data_api_key")
                or os.environ.get("TWELVE_DATA_API_KEY")
                or ""
            ),
            alpha_vantage_api_key=str(
                values.get("alpha_vantage_api_key")
                or os.environ.get("ALPHA_VANTAGE_API_KEY")
                or ""
            ),
            max_rows=int(values.get("finance_max_rows", 10_000)),
            proxy=str(
                values.get("finance_proxy")
                or os.environ.get("FINANCE_HTTP_PROXY")
                or ""
            ),
        ),
    )
    return registry


__all__ = [
    "FinanceAdapter",
    "FinanceInstrument",
    "INSTRUMENTS",
    "ParsedFinanceQuery",
    "ProviderBinding",
    "parse_finance_query",
    "register_finance_adapter",
]
