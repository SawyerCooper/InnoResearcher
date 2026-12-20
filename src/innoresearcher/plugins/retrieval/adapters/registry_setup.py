"""Compose all default adapter capability registrations."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from innoresearcher.plugins.retrieval.adapters.ddg import register_ddg_adapter
from innoresearcher.plugins.retrieval.adapters.exa import register_exa_adapter
from innoresearcher.plugins.retrieval.adapters.github import register_github_adapter
from innoresearcher.plugins.retrieval.adapters.nasa_ads import register_nasa_ads_adapter
from innoresearcher.plugins.retrieval.adapters.openlibrary import register_openlibrary_adapter
from innoresearcher.plugins.retrieval.adapters.pubchem import register_pubchem_adapter
from innoresearcher.plugins.retrieval.adapters.pubmed import register_pubmed_adapter
from innoresearcher.plugins.retrieval.adapters.semantic_scholar import (
    register_semantic_scholar_adapter,
)
from innoresearcher.plugins.retrieval.adapters.stackexchange import register_stackexchange_adapter
from innoresearcher.plugins.retrieval.adapters.wayback import register_wayback_adapter
from innoresearcher.plugins.retrieval.adapters.wikipedia import register_wikipedia_adapter
from innoresearcher.plugins.retrieval.adapters.zenodo import register_zenodo_adapter
from innoresearcher.plugins.retrieval.finance import register_finance_adapter
from innoresearcher.plugins.retrieval.registry import AdapterRegistry

Registrar = Callable[..., AdapterRegistry]

_REGISTRARS: tuple[Registrar, ...] = (
    register_exa_adapter,
    register_ddg_adapter,
    register_wikipedia_adapter,
    register_semantic_scholar_adapter,
    register_pubmed_adapter,
    register_github_adapter,
    register_stackexchange_adapter,
    register_zenodo_adapter,
    register_openlibrary_adapter,
    register_pubchem_adapter,
    register_wayback_adapter,
    register_nasa_ads_adapter,
    register_finance_adapter,
)


def register_default_adapters(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    """Register every default retrieval adapter through its module-owned registrar."""
    for registrar in _REGISTRARS:
        registrar(registry, settings=settings)
    return registry


__all__ = ["register_default_adapters"]
