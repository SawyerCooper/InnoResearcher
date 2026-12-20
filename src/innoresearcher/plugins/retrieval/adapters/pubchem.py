"""Native PubChem chemistry compound adapter."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from innoresearcher.plugins.retrieval.adapters.http import HttpRetrievalAdapter
from innoresearcher.plugins.retrieval.models import (
    RetrievalCapabilities,
    RetrievalItem,
    RetrievalRequest,
    SourceType,
)
from innoresearcher.plugins.retrieval.registry import AdapterRegistry


class PubChemAdapter(HttpRetrievalAdapter):
    match_terms = (
        "compound",
        "molecule",
        "chemical",
        "pubchem",
        "smiles",
        "化合物",
        "分子",
        "化学",
    )
    adapter_id = "pubchem"
    source_type = SourceType.CHEMISTRY
    publisher = "PubChem"
    default_endpoint = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
    # snippet is an adapter-composed formula/weight label.

    def _retrieve_items(self, request: RetrievalRequest) -> list[RetrievalItem]:
        encoded = quote(request.query[:200], safe="")
        response = self._request(
            "GET",
            f"{self.default_endpoint}{encoded}/property/"
            "Title,MolecularFormula,MolecularWeight,CanonicalSMILES,InChIKey/JSON",
        )
        rows = (response.json().get("PropertyTable") or {}).get("Properties") or []
        return [
            self._item(
                request,
                title=str(row.get("Title") or request.query),
                url=f"https://pubchem.ncbi.nlm.nih.gov/compound/{row.get('CID')}",
                content=(
                    f"{row.get('MolecularFormula', '')}; "
                    f"molecular weight {row.get('MolecularWeight', '')}"
                ),
                external_id=f"pubchem:{row.get('CID')}",
                metadata={
                    **row,
                    # Provider-native rows are rendered as inline Evidence by
                    # Search; they are not executable analysis datasets.
                    "structured_records": [row],
                    "structured_label": str(row.get("Title") or request.query),
                    "structured_data_type": "value",
                },
            )
            for row in rows
        ]


def register_pubchem_adapter(
    registry: AdapterRegistry,
    *,
    settings: dict[str, Any] | None = None,
) -> AdapterRegistry:
    del settings
    registry.register(
        RetrievalCapabilities(
            adapter_id="pubchem",
            purpose="Chemistry compound structured data (identifiers, properties, structures) via the PubChem database.",
            boundary="Named-compound structured lookups only — not organic-chemistry literature or narrative explanations.",
            best_for=[
                "compound identifiers, molecular properties, structure data for a named chemical"
            ],
            not_for=[
                "chemistry literature review or mechanism explanations (use semantic_scholar/pubmed)"
            ],
            cost_tier="free",
        ),
        lambda: PubChemAdapter(),
    )
    return registry


__all__ = ["PubChemAdapter", "register_pubchem_adapter"]
