"""Task-local, lossless source identity registry (single authority for source metadata)."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from innoresearcher.core.models import SourceIdentityPayload
from innoresearcher.core.sources.citation_index import source_id_for_url
from innoresearcher.core.text_io import atomic_write_json, read_json_safe

SOURCE_REGISTRY_REL = Path("sources/source_registry.json")
SOURCE_REGISTRY_VERSION = 1


def _identity_key(identity: SourceIdentityPayload) -> str:
    canonical = (
        identity.canonical_value
        or identity.normalized_url
        or identity.doi
        or identity.accession
        or identity.url
        or identity.source_family_id
    )
    return f"{identity.scheme.casefold()}:{canonical.casefold()}"


class SourceRegistryStore:
    """Merge, index, and atomically persist complete source identities by family."""

    def __init__(self, task_dir: str | Path, *, rel_path: Path = SOURCE_REGISTRY_REL) -> None:
        self.task_dir = Path(task_dir)
        self.path = self.task_dir / rel_path
        self._families: dict[str, dict[str, SourceIdentityPayload]] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.is_file():
            return
        payload = read_json_safe(self.path)
        if not isinstance(payload, dict) or payload.get("schema_version") != SOURCE_REGISTRY_VERSION:
            return
        families = payload.get("families")
        if not isinstance(families, dict):
            return
        for family_id, rows in families.items():
            clean_family = str(family_id or "").strip()
            if not clean_family or not isinstance(rows, list):
                continue
            bucket = self._families.setdefault(clean_family, {})
            for row in rows:
                try:
                    identity = SourceIdentityPayload.model_validate(row)
                except ValueError:
                    continue
                bucket[_identity_key(identity)] = identity

    def register(self, identities: Iterable[SourceIdentityPayload]) -> int:
        added = 0
        for identity in identities:
            family_id = identity.source_family_id.strip()
            if not family_id:
                continue
            bucket = self._families.setdefault(family_id, {})
            key = _identity_key(identity)
            if key not in bucket:
                added += 1
            bucket[key] = identity
        return added

    def resolve(self, source_family_ids: Iterable[str]) -> list[SourceIdentityPayload]:
        resolved: list[SourceIdentityPayload] = []
        seen: set[str] = set()
        for family_id in source_family_ids:
            for key, identity in self._families.get(str(family_id), {}).items():
                if key not in seen:
                    seen.add(key)
                    resolved.append(identity)
        return resolved

    def to_citation_registry(self) -> dict[str, dict[str, Any]]:
        """Project all registered URL-bearing identities into ``{source_id: {...}}``."""
        citation_map: dict[str, dict[str, Any]] = {}
        for family_id, bucket in sorted(self._families.items()):
            for _key, identity in sorted(bucket.items()):
                url = identity.url or identity.normalized_url or (identity.resolvable_uri or "")
                if not url:
                    continue
                try:
                    sid = source_id_for_url(url)
                except ValueError:
                    continue
                if sid in citation_map:
                    continue
                citation_map[sid] = {
                    "url": url,
                    "title": identity.title or url,
                    "source_family_id": family_id,
                    "adapter_id": identity.adapter_id,
                    "doi": identity.doi,
                }
        return citation_map

    @property
    def family_count(self) -> int:
        return len(self._families)

    @property
    def family_ids(self) -> set[str]:
        return set(self._families)

    def save_atomic(self) -> None:
        payload = {
            "schema_version": SOURCE_REGISTRY_VERSION,
            "families": {
                family_id: [
                    identity.model_dump(mode="json")
                    for _key, identity in sorted(bucket.items())
                ]
                for family_id, bucket in sorted(self._families.items())
            },
        }
        atomic_write_json(self.path, payload)


__all__ = [
    "SOURCE_REGISTRY_REL",
    "SOURCE_REGISTRY_VERSION",
    "SourceRegistryStore",
]
