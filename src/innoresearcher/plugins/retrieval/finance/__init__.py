"""Structured finance retrieval package."""

from innoresearcher.plugins.retrieval.finance.adapter import (
    FinanceAdapter,
    register_finance_adapter,
)
from innoresearcher.plugins.retrieval.finance.models import (
    INSTRUMENTS,
    FinanceInstrument,
    ProviderBinding,
)
from innoresearcher.plugins.retrieval.finance.parser import (
    ParsedFinanceQuery,
    alias_matches,
    parse_finance_query,
)
from innoresearcher.plugins.retrieval.finance.providers import (
    FinanceProvider,
    FinanceProviderContext,
)

__all__ = [
    "FinanceAdapter",
    "FinanceInstrument",
    "FinanceProvider",
    "FinanceProviderContext",
    "INSTRUMENTS",
    "ParsedFinanceQuery",
    "ProviderBinding",
    "alias_matches",
    "parse_finance_query",
    "register_finance_adapter",
]
