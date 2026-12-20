"""HTTP-backed FinanceProvider implementations."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from typing import Any

from innoresearcher.plugins.retrieval.finance.models import ProviderBinding
from innoresearcher.plugins.retrieval.finance.parser import ParsedFinanceQuery
from innoresearcher.plugins.retrieval.finance.providers.base import (
    YAHOO_USER_AGENT,
    FinanceProviderContext,
    epoch_seconds,
    number,
)


class StooqProvider:
    provider_id = "stooq"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        interval = {"1wk": "w", "1mo": "m"}.get(query.interval, "d")
        params: dict[str, Any] = {"s": binding.symbol.lower(), "i": interval}
        if query.start_date:
            params["d1"] = query.start_date.replace("-", "")
        if query.end_date:
            params["d2"] = query.end_date.replace("-", "")
        response = context.request("GET", "https://stooq.com/q/d/l/", params=params)
        if response.text.lstrip().startswith("<"):
            raise RuntimeError("Stooq returned HTML instead of CSV (blocked or verification gate)")
        if "No data" in response.text:
            return [], "https://stooq.com/"
        rows: list[dict[str, Any]] = []
        for raw in csv.DictReader(io.StringIO(response.text)):
            if not raw.get("Date"):
                continue
            rows.append(
                {
                    "date": raw["Date"],
                    "open": number(raw.get("Open")),
                    "high": number(raw.get("High")),
                    "low": number(raw.get("Low")),
                    "close": number(raw.get("Close")),
                    "adjusted_close": None,
                    "volume": number(raw.get("Volume")),
                    "value": number(raw.get("Close")),
                }
            )
        return rows[-context.max_rows :], "https://stooq.com/"


class FredProvider:
    provider_id = "fred"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        if not context.fred_api_key:
            raise RuntimeError("FRED API key is not configured")
        params: dict[str, Any] = {
            "series_id": binding.symbol,
            "api_key": context.fred_api_key,
            "file_type": "json",
            "sort_order": "asc",
            "limit": context.max_rows,
        }
        if query.start_date:
            params["observation_start"] = query.start_date
        if query.end_date:
            params["observation_end"] = query.end_date
        payload = context.request(
            "GET",
            "https://api.stlouisfed.org/fred/series/observations",
            params=params,
        ).json()
        rows = []
        for raw in payload.get("observations") or []:
            value = number(raw.get("value"))
            if value is None:
                continue
            rows.append(
                {
                    "date": str(raw.get("date") or ""),
                    "open": None,
                    "high": None,
                    "low": None,
                    "close": value,
                    "adjusted_close": None,
                    "volume": None,
                    "value": value,
                }
            )
        return rows, f"https://fred.stlouisfed.org/series/{binding.symbol}"


class NasdaqDataLinkProvider:
    provider_id = "nasdaq_data_link"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        if not context.nasdaq_data_link_api_key:
            raise RuntimeError("Nasdaq Data Link API key is not configured")
        params: dict[str, Any] = {
            "api_key": context.nasdaq_data_link_api_key,
            "order": "asc",
            "rows": context.max_rows,
        }
        if query.start_date:
            params["start_date"] = query.start_date
        if query.end_date:
            params["end_date"] = query.end_date
        payload = context.request(
            "GET",
            f"https://data.nasdaq.com/api/v3/datasets/{binding.symbol}.json",
            params=params,
        ).json()
        dataset = payload.get("dataset") or {}
        columns = [str(column) for column in dataset.get("column_names") or []]
        date_index = columns.index("Date") if "Date" in columns else 0
        value_index = next(
            (
                columns.index(name)
                for name in ("Value", "Close", "USD (AM)", "USD", "Price")
                if name in columns
            ),
            1,
        )
        rows = []
        for raw in dataset.get("data") or []:
            if len(raw) <= max(date_index, value_index):
                continue
            value = number(raw[value_index])
            if value is None:
                continue
            rows.append(
                {
                    "date": str(raw[date_index]),
                    "open": None,
                    "high": None,
                    "low": None,
                    "close": value,
                    "adjusted_close": None,
                    "volume": None,
                    "value": value,
                }
            )
        return rows, f"https://data.nasdaq.com/data/{binding.symbol}"


class YahooChartProvider:
    provider_id = "yahoo_chart"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        """Read Yahoo's public chart endpoint over this adapter's own HTTP client.

        Distinct from ``_fetch_yfinance``, which drives the yfinance package:
        that library maintains its own cookie/crumb session outside this
        adapter, so it bypasses the base class's timeout, retry, and (crucially)
        the ``HTTPS_PROXY`` environment proxy that ``httpx`` honours. Yahoo is
        the only free source carrying actual index levels — every keyed provider
        we have (Tiingo/EODHD/Twelve Data) sells indices as a paid tier and
        exposes only tracker ETFs on the free tier — so it is worth reaching
        over a path we fully control.
        """
        interval = {"1h": "1h", "1wk": "1wk", "1mo": "1mo"}.get(query.interval, "1d")
        params: dict[str, Any] = {"interval": interval}
        params["period1"] = epoch_seconds(query.start_date) if query.start_date else 0
        # Yahoo treats period2 as exclusive-ish; pad a day so the requested end
        # date's own bar is always included.
        params["period2"] = (
            epoch_seconds(query.end_date) + 86_400
            if query.end_date
            else int(datetime.now(UTC).timestamp()) + 86_400
        )
        payload = context.request(
            "GET",
            f"https://query1.finance.yahoo.com/v8/finance/chart/{binding.symbol}",
            params=params,
            headers={"User-Agent": YAHOO_USER_AGENT},
        ).json()
        source_url = f"https://finance.yahoo.com/quote/{binding.symbol}"
        results = ((payload.get("chart") or {}).get("result")) or []
        if not results:
            return [], source_url
        result = results[0]
        stamps = result.get("timestamp") or []
        indicators = result.get("indicators") or {}
        quote = (indicators.get("quote") or [{}])[0] or {}
        adjclose = ((indicators.get("adjclose") or [{}])[0] or {}).get("adjclose") or []
        # Timestamps are UTC epochs at the *local* market open, so a naive UTC
        # date shifts the trading day for markets far east of UTC (NZX opens
        # 22:00 UTC the previous day). Shift by the exchange's own offset.
        offset = int((result.get("meta") or {}).get("gmtoffset") or 0)

        def _at(series: Any, index: int) -> float | None:
            values = series or []
            return number(values[index]) if index < len(values) else None

        rows: list[dict[str, Any]] = []
        for index, stamp in enumerate(stamps):
            close = _at(quote.get("close"), index)
            if close is None:
                continue  # Yahoo pads market holidays with null bars
            rows.append(
                {
                    "date": datetime.fromtimestamp(int(stamp) + offset, tz=UTC)
                    .date()
                    .isoformat(),
                    "open": _at(quote.get("open"), index),
                    "high": _at(quote.get("high"), index),
                    "low": _at(quote.get("low"), index),
                    "close": close,
                    "adjusted_close": _at(adjclose, index),
                    "volume": _at(quote.get("volume"), index),
                    "value": close,
                }
            )
        return rows[-context.max_rows :], source_url


class TiingoProvider:
    provider_id = "tiingo"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        if not context.tiingo_api_key:
            raise RuntimeError("Tiingo API key is not configured")
        params: dict[str, Any] = {"token": context.tiingo_api_key, "format": "json"}
        if query.start_date:
            params["startDate"] = query.start_date
        if query.end_date:
            params["endDate"] = query.end_date
        is_fx = binding.symbol.startswith("fx:")
        ticker = binding.symbol[3:] if is_fx else binding.symbol
        if is_fx:
            params["resampleFreq"] = {"1wk": "1week", "1mo": "1month"}.get(
                query.interval, "1day"
            )
            url = f"https://api.tiingo.com/tiingo/fx/{ticker}/prices"
        else:
            params["resampleFreq"] = {"1wk": "weekly", "1mo": "monthly"}.get(
                query.interval, "daily"
            )
            url = f"https://api.tiingo.com/tiingo/daily/{ticker}/prices"
        payload = context.request("GET", url, params=params).json()
        rows: list[dict[str, Any]] = []
        for raw in payload if isinstance(payload, list) else []:
            close = number(raw.get("close"))
            if close is None:
                continue
            rows.append(
                {
                    "date": str(raw.get("date") or "")[:10],
                    "open": number(raw.get("open")),
                    "high": number(raw.get("high")),
                    "low": number(raw.get("low")),
                    "close": close,
                    "adjusted_close": number(raw.get("adjClose")),
                    "volume": number(raw.get("volume")),
                    "value": close,
                }
            )
        kind = "fx" if is_fx else "stock"
        return rows[-context.max_rows :], f"https://www.tiingo.com/{kind}/{ticker}"


class EodhdProvider:
    provider_id = "eodhd"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        if not context.eodhd_api_key:
            raise RuntimeError("EODHD API key is not configured")
        params: dict[str, Any] = {
            "api_token": context.eodhd_api_key,
            "fmt": "json",
            "period": {"1wk": "w", "1mo": "m"}.get(query.interval, "d"),
        }
        if query.start_date:
            params["from"] = query.start_date
        if query.end_date:
            params["to"] = query.end_date
        payload = context.request(
            "GET", f"https://eodhd.com/api/eod/{binding.symbol}", params=params
        ).json()
        rows: list[dict[str, Any]] = []
        for raw in payload if isinstance(payload, list) else []:
            if not isinstance(raw, dict):
                continue
            close = number(raw.get("close"))
            if close is None:
                continue
            rows.append(
                {
                    "date": str(raw.get("date") or ""),
                    "open": number(raw.get("open")),
                    "high": number(raw.get("high")),
                    "low": number(raw.get("low")),
                    "close": close,
                    "adjusted_close": number(raw.get("adjusted_close")),
                    "volume": number(raw.get("volume")),
                    "value": close,
                }
            )
        return rows[
            -context.max_rows :
        ], f"https://eodhd.com/financial-summary/{binding.symbol}"


class TwelveDataProvider:
    provider_id = "twelvedata"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        if not context.twelve_data_api_key:
            raise RuntimeError("Twelve Data API key is not configured")
        params: dict[str, Any] = {
            "symbol": binding.symbol,
            "interval": {"1wk": "1week", "1mo": "1month"}.get(query.interval, "1day"),
            "apikey": context.twelve_data_api_key,
            "outputsize": min(context.max_rows, 5000),
        }
        if query.start_date:
            params["start_date"] = query.start_date
        if query.end_date:
            params["end_date"] = query.end_date
        payload = context.request(
            "GET", "https://api.twelvedata.com/time_series", params=params
        ).json()
        if payload.get("status") == "error":
            raise RuntimeError(str(payload.get("message") or "Twelve Data error"))
        rows: list[dict[str, Any]] = []
        for raw in payload.get("values") or []:
            close = number(raw.get("close"))
            if close is None:
                continue
            rows.append(
                {
                    "date": str(raw.get("datetime") or "")[:10],
                    "open": number(raw.get("open")),
                    "high": number(raw.get("high")),
                    "low": number(raw.get("low")),
                    "close": close,
                    "adjusted_close": None,
                    "volume": number(raw.get("volume")),
                    "value": close,
                }
            )
        rows.sort(key=lambda row: row["date"])
        slug = binding.symbol.replace("/", "-").lower()
        return rows[-context.max_rows :], f"https://twelvedata.com/markets/{slug}"


class AlphaVantageProvider:
    provider_id = "alpha_vantage"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        if not context.alpha_vantage_api_key:
            raise RuntimeError("Alpha Vantage API key is not configured")
        function = {"1wk": "TIME_SERIES_WEEKLY", "1mo": "TIME_SERIES_MONTHLY"}.get(
            query.interval, "TIME_SERIES_DAILY"
        )
        params = {
            "function": function,
            "symbol": binding.symbol,
            **({"outputsize": "compact"} if function == "TIME_SERIES_DAILY" else {}),
            "apikey": context.alpha_vantage_api_key,
        }
        payload = context.request(
            "GET", "https://www.alphavantage.co/query", params=params
        ).json()
        if "Error Message" in payload or "Note" in payload or "Information" in payload:
            raise RuntimeError(
                str(
                    payload.get("Error Message")
                    or payload.get("Note")
                    or payload.get("Information")
                    or "Alpha Vantage error"
                )
            )
        series_key = next(
            (key for key in payload if key.startswith("Time Series")), None
        )
        rows: list[dict[str, Any]] = []
        for day, raw in (payload.get(series_key) or {}).items():
            if query.start_date and day < query.start_date:
                continue
            if query.end_date and day > query.end_date:
                continue
            close = number(raw.get("4. close"))
            if close is None:
                continue
            rows.append(
                {
                    "date": day,
                    "open": number(raw.get("1. open")),
                    "high": number(raw.get("2. high")),
                    "low": number(raw.get("3. low")),
                    "close": close,
                    "adjusted_close": number(raw.get("5. adjusted close")),
                    "volume": number(raw.get("6. volume") or raw.get("5. volume")),
                    "value": close,
                }
            )
        rows.sort(key=lambda row: row["date"])
        return rows[
            -context.max_rows :
        ], f"https://www.alphavantage.co/query?symbol={binding.symbol}"


class LbmaProvider:
    provider_id = "lbma"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        # LBMA's own public price-chart backend (no key, no ToS gate; the same
        # first-party benchmark that Nasdaq's LBMA/GOLD and the now-discontinued
        # FRED GOLDAMGBD228NLBM series both re-published). Response shape:
        # [{"d": "YYYY-MM-DD", "v": [usd, gbp, eur_or_null]}, ...] since 1968.
        payload = context.request(
            "GET", f"https://prices.lbma.org.uk/json/{binding.symbol}.json"
        ).json()
        rows: list[dict[str, Any]] = []
        for raw in payload if isinstance(payload, list) else []:
            day = str(raw.get("d") or "")
            if query.start_date and day < query.start_date:
                continue
            if query.end_date and day > query.end_date:
                continue
            values = raw.get("v") or []
            close = number(values[0]) if values else None
            if close is None:
                continue
            rows.append(
                {
                    "date": day,
                    "open": None,
                    "high": None,
                    "low": None,
                    "close": close,
                    "adjusted_close": None,
                    "volume": None,
                    "value": close,
                }
            )
        return rows, "https://prices.lbma.org.uk/"


__all__ = [
    "StooqProvider",
    "FredProvider",
    "NasdaqDataLinkProvider",
    "YahooChartProvider",
    "TiingoProvider",
    "EodhdProvider",
    "TwelveDataProvider",
    "AlphaVantageProvider",
    "LbmaProvider",
]
