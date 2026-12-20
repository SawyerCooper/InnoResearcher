"""Default finance provider registration."""

from __future__ import annotations

from collections.abc import Iterable

from innoresearcher.plugins.retrieval.finance.providers.base import FinanceProvider
from innoresearcher.plugins.retrieval.finance.providers.http import (
    AlphaVantageProvider,
    EodhdProvider,
    FredProvider,
    LbmaProvider,
    NasdaqDataLinkProvider,
    StooqProvider,
    TiingoProvider,
    TwelveDataProvider,
    YahooChartProvider,
)
from innoresearcher.plugins.retrieval.finance.providers.yfinance import YFinanceProvider


def build_providers(
    providers: Iterable[FinanceProvider] | None = None,
) -> dict[str, FinanceProvider]:
    configured = (
        list(providers)
        if providers is not None
        else [
            StooqProvider(),
            FredProvider(),
            NasdaqDataLinkProvider(),
            YFinanceProvider(),
            YahooChartProvider(),
            TiingoProvider(),
            EodhdProvider(),
            TwelveDataProvider(),
            AlphaVantageProvider(),
            LbmaProvider(),
        ]
    )
    result: dict[str, FinanceProvider] = {}
    for provider in configured:
        if not provider.provider_id or provider.provider_id in result:
            raise ValueError(
                f"duplicate or empty finance provider id: {provider.provider_id!r}"
            )
        result[provider.provider_id] = provider
    return result


__all__ = ["build_providers"]
