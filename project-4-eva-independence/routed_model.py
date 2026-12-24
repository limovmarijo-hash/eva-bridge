"""Per-request provider routing adapter for EVA's existing chat-client interface.

The adapter performs no discovery or implicit network calls. Provider profiles and
clients must be explicitly configured by the host application.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from provider_router import ProviderProfile, RouteRequest, select_provider


class ProviderRoutingError(RuntimeError):
    """No eligible provider succeeded; contains safe provider IDs and reasons."""

    def __init__(self, message: str, failures: Sequence[tuple[str, str]] = ()):
        super().__init__(message)
        self.failures = tuple(failures)


class RoutedModelClient:
    """Drop-in .chat(messages) client that routes each call independently.

    `clients` maps each profile's provider_id to an already-configured client
    exposing chat(messages). No provider configuration is mutated between calls.
    """

    def __init__(
        self,
        providers: Sequence[ProviderProfile],
        clients: Mapping[str, Any],
        default_request: RouteRequest | None = None,
    ) -> None:
        self._providers = tuple(providers)
        self._clients = dict(clients)
        self._default_request = default_request or RouteRequest()
        ids = [profile.provider_id for profile in self._providers]
        if len(ids) != len(set(ids)):
            raise ValueError("Provider IDs must be unique in a routed client")
        unknown = set(self._clients) - set(ids)
        if unknown:
            raise ValueError("Clients configured for unknown providers: " + ", ".join(sorted(unknown)))
        for profile in self._providers:
            client = self._clients.get(profile.provider_id)
            if client is not None and not callable(getattr(client, "chat", None)):
                raise TypeError("Configured provider client must expose chat(messages)")

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        route_request: RouteRequest | None = None,
    ) -> str:
        request = route_request or self._default_request
        decision = select_provider(self._providers, request)
        if decision.selected is None:
            raise ProviderRoutingError(decision.reason, decision.rejected)

        failures: list[tuple[str, str]] = []
        for profile in (decision.selected, *decision.fallbacks):
            client = self._clients.get(profile.provider_id)
            if client is None:
                failures.append((profile.provider_id, "client_not_configured"))
                continue
            try:
                response = client.chat(messages)
                if not isinstance(response, str):
                    raise TypeError("Provider returned a non-text response")
                return response
            except Exception as exc:
                # Do not expose prompt contents, credentials, or endpoint details.
                failures.append((profile.provider_id, type(exc).__name__))

        raise ProviderRoutingError(
            "All eligible configured providers failed.", failures
        )
