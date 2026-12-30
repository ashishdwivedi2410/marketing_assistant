"""Logs every model call: which agent, which provider and model, tokens, and cost.

Prices change often, so none are hard-coded. To see cost estimates, point
LLM_PRICES_FILE at a JSON file like this (amounts in USD):

    {
      "claude:claude-sonnet-5-6": {"input_per_million": 0.0, "output_per_million": 0.0},
      "runway:gen4.5":            {"per_second": 0.0},
      "gpt-image:gpt-image-2.6-sunburst": {"per_image": 0.0}
    }

Fill in the numbers from each provider's pricing page. Calls without a price
are still logged, with cost_usd = null.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from app.llm.base import Usage


class CostTracker:
    def __init__(self, store: Any, prices: dict[str, dict[str, float]] | None = None):
        self.store = store
        self.prices = prices or {}

    @classmethod
    def from_file(cls, store: Any, path: str) -> CostTracker:
        prices = json.loads(Path(path).read_text()) if path else {}
        return cls(store, prices)

    def estimate(self, provider: str, model: str, usage: Usage | None, units: dict[str, float] | None) -> float | None:
        price = self.prices.get(f"{provider}:{model}")
        if not price:
            return None
        cost = 0.0
        if usage:
            cost += usage.input_tokens / 1_000_000 * price.get("input_per_million", 0)
            cost += usage.output_tokens / 1_000_000 * price.get("output_per_million", 0)
        for unit, amount in (units or {}).items():
            cost += amount * price.get(f"per_{unit.rstrip('s')}", 0)
        return round(cost, 6)

    async def record(
        self,
        *,
        workspace_id: str | None,
        agent: str,
        kind: str,
        provider: str,
        model: str,
        usage: Usage | None = None,
        units: dict[str, float] | None = None,
        ok: bool = True,
        error: str | None = None,
        latency_ms: int | None = None,
    ) -> None:
        await self.store.add_usage(
            {
                "at": time.time(),
                "workspace_id": workspace_id,
                "agent": agent,
                "kind": kind,
                "provider": provider,
                "model": model,
                "input_tokens": usage.input_tokens if usage else 0,
                "output_tokens": usage.output_tokens if usage else 0,
                "units": units or {},
                "cost_usd": self.estimate(provider, model, usage, units) if ok else None,
                "ok": ok,
                "error": error,
                "latency_ms": latency_ms,
            }
        )

    async def summary(self, workspace_id: str) -> dict[str, Any]:
        """Totals per agent and per provider for the Analytics page."""
        rows = await self.store.list_usage(workspace_id)
        by_agent: dict[str, dict[str, Any]] = {}
        by_provider: dict[str, dict[str, Any]] = {}
        for row in rows:
            for key, bucket in ((row["agent"], by_agent), (row["provider"], by_provider)):
                totals = bucket.setdefault(key, {"calls": 0, "failed": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0})
                totals["calls"] += 1
                totals["failed"] += 0 if row["ok"] else 1
                totals["input_tokens"] += row["input_tokens"]
                totals["output_tokens"] += row["output_tokens"]
                totals["cost_usd"] += row["cost_usd"] or 0.0
        return {"by_agent": by_agent, "by_provider": by_provider, "calls": len(rows)}
