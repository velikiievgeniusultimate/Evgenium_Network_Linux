"""Tier and feature metadata decorators compatible with stdlib unittest."""
from __future__ import annotations

from typing import Callable, TypeVar

F = TypeVar("F", bound=Callable[..., object])

ALL_FEATURES = tuple(f"F{i}" for i in range(1, 14))


def tier(level: int) -> Callable[[F], F]:
    """Tag a test method with its E2E tier (1..4, or 0 for infra self-check)."""
    if level not in (0, 1, 2, 3, 4):
        raise ValueError(f"Unsupported tier level: {level}")

    def decorator(func: F) -> F:
        setattr(func, "_e2e_tier", level)
        return func

    return decorator


def feature(*feature_ids: str) -> Callable[[F], F]:
    """Tag a test method with one or more feature IDs (F1..F13)."""
    for fid in feature_ids:
        if fid not in ALL_FEATURES:
            raise ValueError(f"Unknown feature ID: {fid}")

    def decorator(func: F) -> F:
        existing = tuple(getattr(func, "_e2e_features", ()))
        setattr(func, "_e2e_features", existing + tuple(feature_ids))
        return func

    return decorator
