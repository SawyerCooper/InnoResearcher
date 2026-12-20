"""Capability registry and adapter factory for InnoResearcher retrieval plugins."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from threading import RLock
from typing import Any

from innoresearcher.plugins.retrieval.adapters.base import BaseRetrievalAdapter
from innoresearcher.plugins.retrieval.models import RetrievalCapabilities

AdapterFactory = Callable[..., BaseRetrievalAdapter]
AvailabilityCheck = Callable[[], bool | tuple[bool, str]]


@dataclass(frozen=True, slots=True)
class AdapterAvailability:
    available: bool
    reason: str = ""


@dataclass(frozen=True, slots=True)
class _Registration:
    capabilities: RetrievalCapabilities
    factory: AdapterFactory
    availability_check: AvailabilityCheck | None


class AdapterRegistry:
    """Single source of truth for adapter capabilities, availability, and creation."""

    def __init__(self) -> None:
        self._registrations: dict[str, _Registration] = {}
        self._lock = RLock()

    def register(
        self,
        capabilities: RetrievalCapabilities,
        factory: AdapterFactory,
        *,
        availability_check: AvailabilityCheck | None = None,
        replace: bool = False,
    ) -> None:
        adapter_id = capabilities.adapter_id
        with self._lock:
            if adapter_id in self._registrations and not replace:
                raise ValueError(f"adapter already registered: {adapter_id}")
            self._registrations[adapter_id] = _Registration(
                capabilities=capabilities.model_copy(deep=True),
                factory=factory,
                availability_check=availability_check,
            )

    def contains(self, adapter_id: str) -> bool:
        with self._lock:
            return adapter_id in self._registrations

    def capabilities(self, adapter_id: str) -> RetrievalCapabilities:
        with self._lock:
            try:
                capabilities = self._registrations[adapter_id].capabilities
            except KeyError as exc:
                raise KeyError(f"adapter not registered: {adapter_id}") from exc
        return capabilities.model_copy(deep=True)

    def list_capabilities(
        self, *, available_only: bool = False
    ) -> list[RetrievalCapabilities]:
        with self._lock:
            adapter_ids = list(self._registrations)
        if available_only:
            adapter_ids = [
                adapter_id
                for adapter_id in adapter_ids
                if self.availability(adapter_id).available
            ]
        return [self.capabilities(adapter_id) for adapter_id in adapter_ids]

    def adapter_catalog(
        self,
        *,
        exclude: frozenset[str] = frozenset({"exa"}),
    ) -> list[dict[str, Any]]:
        """Return the LLM-readable specialist catalog for query-time routing."""
        entries = [
            {
                "adapter_id": capabilities.adapter_id,
                "purpose": capabilities.purpose,
                "boundary": capabilities.boundary,
                "best_for": list(capabilities.best_for),
                "not_for": list(capabilities.not_for),
                "cost_tier": capabilities.cost_tier,
                "content_modes": list(capabilities.content_modes),
            }
            for capabilities in self.list_capabilities(available_only=True)
            if capabilities.adapter_id not in exclude and capabilities.purpose
        ]
        entries.sort(key=lambda entry: str(entry["adapter_id"]))
        return entries

    def availability(self, adapter_id: str) -> AdapterAvailability:
        with self._lock:
            registration = self._registrations.get(adapter_id)
        if registration is None:
            return AdapterAvailability(False, "adapter is not registered")
        check = registration.availability_check
        if check is None:
            return AdapterAvailability(True)
        try:
            result = check()
        except Exception as exc:
            return AdapterAvailability(False, f"availability check failed: {exc}")
        if isinstance(result, tuple):
            available, reason = result
            return AdapterAvailability(bool(available), str(reason or ""))
        return AdapterAvailability(
            bool(result), "" if result else "adapter is unavailable"
        )

    def create(
        self,
        adapter_id: str,
        *,
        require_available: bool = True,
        **factory_kwargs: Any,
    ) -> BaseRetrievalAdapter:
        with self._lock:
            registration = self._registrations.get(adapter_id)
        if registration is None:
            raise KeyError(f"adapter not registered: {adapter_id}")
        if require_available:
            availability = self.availability(adapter_id)
            if not availability.available:
                raise RuntimeError(
                    f"adapter unavailable: {adapter_id}: {availability.reason}"
                )
        adapter = registration.factory(**factory_kwargs)
        if not isinstance(adapter, BaseRetrievalAdapter):
            raise TypeError(
                f"factory for {adapter_id!r} returned {type(adapter).__name__}, "
                "expected BaseRetrievalAdapter"
            )
        return adapter


def build_adapter_catalog(
    registry: AdapterRegistry,
    *,
    exclude: frozenset[str] = frozenset({"exa"}),
) -> list[dict[str, Any]]:
    return registry.adapter_catalog(exclude=exclude)


__all__ = [
    "AdapterAvailability",
    "AdapterFactory",
    "AdapterRegistry",
    "AvailabilityCheck",
    "build_adapter_catalog",
]
