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


def build_routed_model_client(
    providers: Sequence[ProviderProfile],
    client_configs: Mapping[str, Mapping[str, Any]],
    default_request: RouteRequest | None = None,
    *,
    client_factory: Any | None = None,
) -> "RoutedModelClient":
    """Build configured adapters from explicit endpoint settings.

    Each config requires provider (ollama or openai-compatible) and base_url.
    The model name comes from the matching ProviderProfile, keeping routing
    metadata and the actual inference target aligned. API keys remain caller-owned.
    """
    if client_factory is None:
        from eva_core import ModelClient
        client_factory = ModelClient
    clients: dict[str, Any] = {}
    known_ids = {profile.provider_id for profile in providers}
    unknown = set(client_configs) - known_ids
    if unknown:
        raise ValueError("Endpoint config for unknown providers: " + ", ".join(sorted(unknown)))
    for profile in providers:
        config = client_configs.get(profile.provider_id)
        if config is None:
            continue
        if not isinstance(config, Mapping):
            raise TypeError("Provider endpoint config must be a mapping")
        provider = config.get("provider")
        base_url = config.get("base_url")
        if provider not in {"ollama", "openai-compatible"}:
            raise ValueError("Unsupported model adapter for " + profile.provider_id)
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("A base_url is required for " + profile.provider_id)
        timeout = config.get("timeout", 120)
        if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
            raise ValueError("Provider timeout must be a positive number")
        clients[profile.provider_id] = client_factory(
            provider=provider,
            base_url=base_url,
            model=profile.model,
            api_key=config.get("api_key"),
            timeout=timeout,
        )
    return RoutedModelClient(providers, clients, default_request)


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
        response_format: str | None = None,
    ) -> str:
        if response_format not in (None, "json"):
            raise ValueError("Unsupported routed response format")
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
                json_method = getattr(type(client), "chat_json", None)
                if response_format == "json" and callable(json_method):
                    response = client.chat_json(messages)
                else:
                    response = client.chat(messages)
                if not isinstance(response, str):
                    raise TypeError("Provider returned a non-text response")
                return response
            except Exception as exc:
                # Do not expose prompt contents, credentials, or endpoint details.
                failures.append((profile.provider_id, type(exc).__name__))

        raise ProviderRoutingError(
            "All eligible configured providers failed.", failures,
        )

    def chat_json(
        self,
        messages: list[dict[str, str]],
        *,
        route_request: RouteRequest | None = None,
    ) -> str:
        """Route a request while asking the selected provider for JSON output."""
        return self.chat(
            messages, route_request=route_request, response_format="json"
        )
