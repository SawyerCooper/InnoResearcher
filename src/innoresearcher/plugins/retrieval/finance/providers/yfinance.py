"""Optional yfinance-package provider."""

from __future__ import annotations

from typing import Any

from innoresearcher.plugins.retrieval.finance.models import ProviderBinding
from innoresearcher.plugins.retrieval.finance.parser import ParsedFinanceQuery
from innoresearcher.plugins.retrieval.finance.providers.base import FinanceProviderContext, number


class YFinanceProvider:
    provider_id = "yfinance"

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]:
        try:
            import yfinance as yf
        except ImportError:
            raise RuntimeError("yfinance package is not installed") from None
        kwargs: dict[str, Any] = {"interval": query.interval, "auto_adjust": False}
        if query.start_date:
            kwargs["start"] = query.start_date
        if query.end_date:
            kwargs["end"] = query.end_date
        if not query.start_date and not query.end_date:
            kwargs["period"] = "max"
        frame = yf.Ticker(binding.symbol).history(**kwargs)
        if frame is None or getattr(frame, "empty", True):
            return [], f"https://finance.yahoo.com/quote/{binding.symbol}"
        rows: list[dict[str, Any]] = []
        for index, raw in frame.tail(context.max_rows).iterrows():
            date_value = (
                index.date().isoformat() if hasattr(index, "date") else str(index)[:10]
            )
            rows.append(
                {
                    "date": date_value,
                    "open": number(raw.get("Open")),
                    "high": number(raw.get("High")),
                    "low": number(raw.get("Low")),
                    "close": number(raw.get("Close")),
                    "adjusted_close": number(raw.get("Adj Close")),
                    "volume": number(raw.get("Volume")),
                    "value": number(raw.get("Close")),
                }
            )
        return rows, f"https://finance.yahoo.com/quote/{binding.symbol}"


__all__ = ["YFinanceProvider"]
