from __future__ import annotations

from .base import Strategy
from .tqqq_vix_spy import TqqqVixSpyStrategy


def get_strategy(name: str) -> Strategy:
    strategies: dict[str, type[Strategy]] = {
        TqqqVixSpyStrategy.name: TqqqVixSpyStrategy,
    }
    try:
        return strategies[name]()
    except KeyError as exc:
        available = ", ".join(sorted(strategies))
        raise ValueError(f"Unknown strategy {name!r}. Available: {available}") from exc


__all__ = ["Strategy", "TqqqVixSpyStrategy", "get_strategy"]

