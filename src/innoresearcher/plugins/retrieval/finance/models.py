"""Canonical finance instruments and provider bindings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Quality = Literal["exact", "proxy"]


@dataclass(frozen=True, slots=True)
class ProviderBinding:
    provider: str
    symbol: str
    quality: Quality = "exact"
    frequency: str = "daily"
    note: str = ""


@dataclass(frozen=True, slots=True)
class FinanceInstrument:
    canonical_symbol: str
    name: str
    aliases: tuple[str, ...]
    asset_class: str
    currency: str
    exchange: str = ""
    bindings: tuple[ProviderBinding, ...] = ()


def _b(
    provider: str,
    symbol: str,
    quality: Quality = "exact",
    frequency: str = "daily",
    note: str = "",
) -> ProviderBinding:
    return ProviderBinding(provider, symbol, quality, frequency, note)


INSTRUMENTS: tuple[FinanceInstrument, ...] = (
    FinanceInstrument(
        "gold",
        "Gold spot price",
        ("gold", "xau", "xauusd", "gold price", "黄金", "金价"),
        "commodity",
        "USD",
        bindings=(
            _b(
                "lbma",
                "gold_am",
                note="LBMA official public JSON feed, free, daily since 1968",
            ),
            _b("stooq", "xauusd"),
            _b(
                "tiingo",
                "fx:xauusd",
                note="LBMA-tracking spot via Tiingo FX, free tier >=2020 only",
            ),
            _b("twelvedata", "XAU/USD"),
            _b("eodhd", "XAUUSD.FOREX", note="free tier capped at ~1y history"),
            _b("nasdaq_data_link", "LBMA/GOLD"),
            _b("yfinance", "GC=F", "proxy", note="COMEX futures, not spot"),
        ),
    ),
    FinanceInstrument(
        "silver",
        "Silver spot price",
        ("silver", "xag", "xagusd", "silver price", "白银", "银价"),
        "commodity",
        "USD",
        bindings=(
            _b(
                "lbma",
                "silver",
                note="LBMA official public JSON feed, free, daily since 1968",
            ),
            _b("stooq", "xagusd"),
            _b(
                "tiingo",
                "fx:xagusd",
                note="LBMA-tracking spot via Tiingo FX, free tier >=2020 only",
            ),
            _b("eodhd", "XAGUSD.FOREX", note="free tier capped at ~1y history"),
            _b("nasdaq_data_link", "LBMA/SILVER"),
            _b("yfinance", "SI=F", "proxy", note="COMEX futures, not spot"),
        ),
    ),
    FinanceInstrument(
        "sp500",
        "S&P 500 Index",
        ("s&p 500", "s&p500", "sp500", "sp5", "标普500"),
        "equity_index",
        "USD",
        "US",
        (
            _b("yahoo_chart", "^GSPC"),
            _b("yfinance", "^GSPC"),
            _b("stooq", "^spx"),
            _b(
                "tiingo",
                "spy",
                "proxy",
                note="SPY ETF tracks the index at ~1/10 scale, not the index level itself; "
                "requires allow_proxy=true. Last-resort fallback for networks that cannot "
                "reach Yahoo at all — no keyed provider we have sells index levels",
            ),
        ),
    ),
    FinanceInstrument(
        "nasdaq100",
        "Nasdaq-100 Index",
        ("nasdaq 100", "nasdaq100", "ndx", "纳斯达克100"),
        "equity_index",
        "USD",
        "US",
        (
            _b("yahoo_chart", "^NDX"),
            _b("yfinance", "^NDX"),
            _b("stooq", "^ndx"),
            _b(
                "tiingo",
                "qqq",
                "proxy",
                note="QQQ ETF tracks the index (not 1:1 scale), not the index level itself; "
                "requires allow_proxy=true. See sp500's tiingo binding note for why",
            ),
        ),
    ),
    FinanceInstrument(
        "nasdaq_composite",
        "Nasdaq Composite Index",
        ("nasdaq composite", "ixic", "纳斯达克综合"),
        "equity_index",
        "USD",
        "US",
        (_b("yahoo_chart", "^IXIC"), _b("yfinance", "^IXIC"), _b("stooq", "^ndq")),
    ),
    FinanceInstrument(
        "dow_jones",
        "Dow Jones Industrial Average",
        ("dow jones", "dow", "djia", "dji", "道琼斯"),
        "equity_index",
        "USD",
        "US",
        (
            _b("yahoo_chart", "^DJI"),
            _b("yfinance", "^DJI"),
            _b("stooq", "^dji"),
            _b(
                "tiingo",
                "dia",
                "proxy",
                note="DIA ETF tracks the index at ~1/100 scale, not the index level itself; "
                "requires allow_proxy=true. See sp500's tiingo binding note for why",
            ),
        ),
    ),
    FinanceInstrument(
        "russell2000",
        "Russell 2000 Index",
        ("russell 2000", "russell2000", "rut", "罗素2000"),
        "equity_index",
        "USD",
        "US",
        (
            # no confirmed EODHD/Twelve Data free-tier symbol found for the index itself
            _b("yahoo_chart", "^RUT"),
            _b("yfinance", "^RUT"),
            _b(
                "tiingo",
                "iwm",
                "proxy",
                note="IWM ETF tracks the index (not 1:1 scale), not the index level itself; "
                "requires allow_proxy=true. See sp500's tiingo binding note for why",
            ),
        ),
    ),
    FinanceInstrument(
        "hang_seng",
        "Hang Seng Index",
        ("hang seng", "hsi", "恒生"),
        "equity_index",
        "HKD",
        "HKEX",
        (_b("yahoo_chart", "^HSI"), _b("yfinance", "^HSI"), _b("stooq", "^hsi")),
    ),
    FinanceInstrument(
        "nikkei225",
        "Nikkei 225",
        ("nikkei 225", "nikkei", "日经225"),
        "equity_index",
        "JPY",
        "TSE",
        (_b("yahoo_chart", "^N225"), _b("yfinance", "^N225"), _b("stooq", "^nkx")),
    ),
    FinanceInstrument(
        "ftse100",
        "FTSE 100 Index",
        ("ftse 100", "ftse", "富时100"),
        "equity_index",
        "GBP",
        "LSE",
        (_b("yahoo_chart", "^FTSE"), _b("yfinance", "^FTSE"), _b("stooq", "^ftm")),
    ),
    FinanceInstrument(
        "dax",
        "DAX Performance Index",
        ("germany dax", "dax", "德国dax"),
        "equity_index",
        "EUR",
        "XETRA",
        (_b("yahoo_chart", "^GDAXI"), _b("yfinance", "^GDAXI"), _b("stooq", "^dax")),
    ),
    FinanceInstrument(
        "bel20",
        "BEL 20 Index",
        ("bel20", "bel 20", "bfx", "belgium 20"),
        "equity_index",
        "EUR",
        "Euronext Brussels",
        (
            _b("yahoo_chart", "^BFX"),
            _b("yfinance", "^BFX"),
            _b("eodhd", "BFX.INDX", note="free tier capped at ~1y history"),
        ),
    ),
    FinanceInstrument(
        "cac40",
        "CAC 40 Index",
        ("cac40", "cac 40", "french cac", "france cac"),
        "equity_index",
        "EUR",
        "Euronext Paris",
        (
            _b("yahoo_chart", "^FCHI"),
            _b("yfinance", "^FCHI"),
            _b("eodhd", "FCHI.INDX", note="free tier capped at ~1y history"),
        ),
    ),
    FinanceInstrument(
        "euronext100",
        "Euronext 100 Index",
        ("euronext 100", "euronext100", "n100"),
        "equity_index",
        "EUR",
        "Euronext",
        (
            _b("yahoo_chart", "^N100"),
            _b("yfinance", "^N100"),
            _b("eodhd", "N100.INDX", note="free tier capped at ~1y history"),
        ),
    ),
    FinanceInstrument(
        "nyse_composite",
        "NYSE Composite Index",
        ("nyse composite", "nya"),
        "equity_index",
        "USD",
        "NYSE",
        (
            _b("yahoo_chart", "^NYA"),
            _b("yfinance", "^NYA"),
            _b("eodhd", "NYA.INDX", note="free tier capped at ~1y history"),
        ),
    ),
    FinanceInstrument(
        "nyse_amex_composite",
        "NYSE American Composite Index",
        ("nyse amex", "amex composite", "xax"),
        "equity_index",
        "USD",
        "NYSE American",
        (
            _b("yahoo_chart", "^XAX"),
            _b("yfinance", "^XAX"),
            _b("eodhd", "XAX.INDX", note="free tier capped at ~1y history"),
        ),
    ),
    FinanceInstrument(
        "nzx50",
        "NZX 50 Index",
        (
            "nzx",
            "nzx 50",
            "nzx50",
            "new zealand 50",
            "nzx index",
            "nzx stock index",
            "new zealand exchange index",
        ),
        "equity_index",
        "NZD",
        "NZX",
        (
            _b("yahoo_chart", "^NZ50"),
            _b("yfinance", "^NZ50"),
            _b("eodhd", "NZ50.INDX", note="free tier capped at ~1y history"),
        ),
    ),
    FinanceInstrument(
        "omx_stockholm30",
        "OMX Stockholm 30 Index",
        (
            "omx stockholm 30",
            "omx stockholm index",
            "stockholm stock index",
            "omxs30",
            "stockholm 30",
        ),
        "equity_index",
        "SEK",
        "Nasdaq Stockholm",
        (
            _b("yahoo_chart", "^OMX"),
            _b("yfinance", "^OMX"),
            _b("stooq", "^omx"),
            _b("eodhd", "OMX.INDX", note="free tier capped at ~1y history"),
        ),
    ),
    FinanceInstrument(
        "wti_crude",
        "WTI crude oil spot price",
        ("crude oil", "wti", "oil price", "wti原油", "原油"),
        "commodity",
        "USD",
        bindings=(
            _b("fred", "DCOILWTICO"),
            _b("yfinance", "CL=F", "proxy", note="NYMEX futures, not spot"),
        ),
    ),
    FinanceInstrument(
        "brent_crude",
        "Brent crude oil spot price",
        ("brent", "brent crude", "布伦特"),
        "commodity",
        "USD",
        bindings=(
            _b("fred", "DCOILBRENTEU"),
            _b("yfinance", "BZ=F", "proxy", note="ICE futures, not spot"),
        ),
    ),
    FinanceInstrument(
        "us10y",
        "10-Year Treasury Constant Maturity Rate",
        ("10 year treasury", "10-year treasury", "treasury yield", "us10y", "10年美债"),
        "macro_rate",
        "percent",
        bindings=(
            _b("fred", "DGS10"),
            _b("yfinance", "^TNX", "proxy", note="quoted yield index"),
        ),
    ),
    FinanceInstrument(
        "fed_funds_rate",
        "Effective Federal Funds Rate",
        ("fed funds", "federal funds", "fed funds rate", "联邦基金利率"),
        "macro_rate",
        "percent",
        bindings=(_b("fred", "FEDFUNDS", frequency="monthly"),),
    ),
    FinanceInstrument(
        "us_cpi",
        "US Consumer Price Index",
        ("consumer price index", "us cpi", "cpi", "美国cpi"),
        "macro_series",
        "index",
        bindings=(_b("fred", "CPIAUCSL", frequency="monthly"),),
    ),
    FinanceInstrument(
        "usd_cny",
        "USD/CNY exchange rate",
        ("usd cny", "usdcny", "cny exchange rate", "人民币汇率", "美元兑人民币"),
        "fx",
        "CNY",
        bindings=(_b("fred", "DEXCHUS"), _b("yfinance", "CNY=X")),
    ),
)

__all__ = ["FinanceInstrument", "INSTRUMENTS", "ProviderBinding"]
