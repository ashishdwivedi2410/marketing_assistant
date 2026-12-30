"""Builds every long-lived object once (store, model router, integrations).

The API keeps one Services object on app.state; each worker process builds
its own at startup.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.config import Settings
from app.core.security import TokenCipher
from app.integrations.registry import IntegrationRegistry
from app.llm.cost_tracker import CostTracker
from app.llm.registry import ProviderRegistry
from app.llm.router import LLMRouter
from app.services.cache import NullCache, create_cache
from app.services.store import create_store


@dataclass
class Services:
    settings: Settings
    store: Any
    providers: ProviderRegistry
    costs: CostTracker
    router: LLMRouter
    integrations: IntegrationRegistry
    cipher: TokenCipher
    cache: NullCache


def build_services(settings: Settings) -> Services:
    store = create_store(settings)
    providers = ProviderRegistry(settings)
    costs = CostTracker.from_file(store, settings.llm_prices_file)
    cache = create_cache(settings)
    return Services(
        settings=settings,
        store=store,
        providers=providers,
        costs=costs,
        router=LLMRouter(providers, store, costs, timeout=settings.llm_timeout_seconds),
        integrations=IntegrationRegistry(settings, cache=cache),
        cipher=TokenCipher(settings),
        cache=cache,
    )
