"""Free-first, privacy-aware inference provider selection for independent EVA.

Routing is advisory: it selects a configured provider but never sends data,
loads models, makes paid calls, or silently authorizes external disclosure.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class ProviderProfile:
    provider_id: str
    model: str
    capabilities: frozenset[str]
    cost: str  # "free", "paid", or "unknown"
    locality: str  # "local" or "external"
    available: bool
    priority: int = 0

    def __post_init__(self) -> None:
        if not self.provider_id.strip() or not self.model.strip():
            raise ValueError("Provider ID and model are required")
        if self.cost not in {"free", "paid", "unknown"}:
            raise ValueError("Invalid provider cost classification")
        if self.locality not in {"local", "external"}:
            raise ValueError("Invalid provider locality")
        if not isinstance(self.available, bool):
            raise ValueError("Provider availability must be explicit")
        if any(not isinstance(item, str) or not item.strip() for item in self.capabilities):
            raise ValueError("Capabilities must be non-empty strings")


@dataclass(frozen=True)
class RouteRequest:
    required_capabilities: frozenset[str] = frozenset()
    data_sensitivity: str = "internal"  # public, internal, private
    free_only: bool = True
    allow_external: bool = False
    external_data_approved: bool = False

    def __post_init__(self) -> None:
        if self.data_sensitivity not in {"public", "internal", "private"}:
            raise ValueError("Invalid data sensitivity")
        if self.data_sensitivity != "public" and self.allow_external and not self.external_data_approved:
            # The request may still be routed locally; external candidates are filtered.
            return


@dataclass(frozen=True)
class RouteDecision:
    selected: ProviderProfile | None
    fallbacks: tuple[ProviderProfile, ...]
    rejected: tuple[tuple[str, str], ...]
    reason: str


def select_provider(
    providers: Iterable[ProviderProfile], request: RouteRequest
) -> RouteDecision:
    """Choose a suitable configured provider without making a network request."""
    candidates = []
    rejected: list[tuple[str, str]] = []
    seen: set[str] = set()

    for provider in providers:
        if provider.provider_id in seen:
            rejected.append((provider.provider_id, "duplicate_provider_id"))
            continue
        seen.add(provider.provider_id)

        if not provider.available:
            rejected.append((provider.provider_id, "unavailable"))
        elif request.free_only and provider.cost != "free":
            rejected.append((provider.provider_id, "not_verified_free"))
        elif not request.free_only and provider.cost == "unknown":
            rejected.append((provider.provider_id, "unknown_cost"))
        elif not request.required_capabilities.issubset(provider.capabilities):
            rejected.append((provider.provider_id, "missing_capability"))
        elif provider.locality == "external" and not request.allow_external:
            rejected.append((provider.provider_id, "external_provider_disabled"))
        elif provider.locality == "external" and request.data_sensitivity != "public" and not request.external_data_approved:
            rejected.append((provider.provider_id, "external_data_not_approved"))
        else:
            candidates.append(provider)

    # Local execution is preferred for privacy. Explicit priority breaks ties.
    candidates.sort(
        key=lambda item: (
            item.locality != "local",
            -item.priority,
            item.provider_id,
        )
    )
    if not candidates:
        return RouteDecision(
            selected=None,
            fallbacks=(),
            rejected=tuple(rejected),
            reason="No configured provider satisfies availability, cost, capability, and privacy policy.",
        )

    selected, *fallbacks = candidates
    return RouteDecision(
        selected=selected,
        fallbacks=tuple(fallbacks),
        rejected=tuple(rejected),
        reason=(
            "Selected the highest-priority eligible local provider."
            if selected.locality == "local"
            else "No eligible local provider; external use is explicitly allowed by this request."
        ),
    )
