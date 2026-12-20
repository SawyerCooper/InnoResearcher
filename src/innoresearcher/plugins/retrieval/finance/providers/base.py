"""Finance provider protocol, execution context, and shared scalars."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from innoresearcher.plugins.retrieval.finance.models import ProviderBinding
from innoresearcher.plugins.retrieval.finance.parser import ParsedFinanceQuery
from innoresearcher.plugins.retrieval.http_transport import HttpTransport

YAHOO_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


@dataclass(frozen=True, slots=True)
class FinanceProviderContext:
    transport: HttpTransport
    max_rows: int = 10_000
    fred_api_key: str = ""
    nasdaq_data_link_api_key: str = ""
    tiingo_api_key: str = ""
    eodhd_api_key: str = ""
    twelve_data_api_key: str = ""
    alpha_vantage_api_key: str = ""

    @property
    def secrets(self) -> tuple[str, ...]:
        return tuple(
            value
            for value in (
                self.fred_api_key,
                self.nasdaq_data_link_api_key,
                self.tiingo_api_key,
                self.eodhd_api_key,
                self.twelve_data_api_key,
                self.alpha_vantage_api_key,
            )
            if value
        )

    def request(self, method: str, url: str, **kwargs: Any):
        return self.transport.request(method, url, secrets=self.secrets, **kwargs)


class FinanceProvider(Protocol):
    provider_id: str

    def fetch(
        self,
        binding: ProviderBinding,
        query: ParsedFinanceQuery,
        context: FinanceProviderContext,
    ) -> tuple[list[dict[str, Any]], str]: ...


def number(value: Any) -> float | None:
    if value in (None, "", "."):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return None if result != result else result


def epoch_seconds(iso_date: str) -> int:
    try:
        parsed = datetime.fromisoformat(iso_date)
    except (TypeError, ValueError):
        return 0
    return int(parsed.replace(tzinfo=UTC).timestamp())


__all__ = [
    "FinanceProvider",
    "FinanceProviderContext",
    "YAHOO_USER_AGENT",
    "epoch_seconds",
    "number",
]
