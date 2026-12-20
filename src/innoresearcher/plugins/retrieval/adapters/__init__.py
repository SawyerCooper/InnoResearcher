"""Retrieval adapter exports."""

from __future__ import annotations

from innoresearcher.plugins.retrieval.adapters.base import BaseRetrievalAdapter
from innoresearcher.plugins.retrieval.adapters.ddg import DuckDuckGoAdapter
from innoresearcher.plugins.retrieval.adapters.exa import ExaAdapter, register_exa_adapter
from innoresearcher.plugins.retrieval.adapters.github import GitHubAdapter
from innoresearcher.plugins.retrieval.adapters.http import HttpRetrievalAdapter
from innoresearcher.plugins.retrieval.adapters.nasa_ads import NasaAdsAdapter
from innoresearcher.plugins.retrieval.adapters.openlibrary import OpenLibraryAdapter
from innoresearcher.plugins.retrieval.adapters.pubchem import PubChemAdapter
from innoresearcher.plugins.retrieval.adapters.pubmed import PubMedAdapter
from innoresearcher.plugins.retrieval.adapters.registry_setup import register_default_adapters
from innoresearcher.plugins.retrieval.adapters.semantic_scholar import SemanticScholarAdapter
from innoresearcher.plugins.retrieval.adapters.stackexchange import StackExchangeAdapter
from innoresearcher.plugins.retrieval.adapters.wayback import WaybackAdapter
from innoresearcher.plugins.retrieval.adapters.wikipedia import WikipediaAdapter
from innoresearcher.plugins.retrieval.adapters.zenodo import ZenodoAdapter
from innoresearcher.plugins.retrieval.finance import (
    FinanceAdapter,
    parse_finance_query,
    register_finance_adapter,
)

__all__ = [
    "BaseRetrievalAdapter",
    "DuckDuckGoAdapter",
    "ExaAdapter",
    "FinanceAdapter",
    "GitHubAdapter",
    "HttpRetrievalAdapter",
    "NasaAdsAdapter",
    "OpenLibraryAdapter",
    "PubChemAdapter",
    "PubMedAdapter",
    "SemanticScholarAdapter",
    "StackExchangeAdapter",
    "WaybackAdapter",
    "WikipediaAdapter",
    "ZenodoAdapter",
    "parse_finance_query",
    "register_default_adapters",
    "register_exa_adapter",
    "register_finance_adapter",
]
