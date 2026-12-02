"""Thread-safe lightweight in-memory cache keeping immutable static loads fast without hiding dynamic runs."""

from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, Tuple


def cached_resource(maxsize: int = 16) -> Callable:
    """Thin alias around functools.lru_cache explicitly reserved for immutable read-only artifacts."""
    return lru_cache(maxsize=maxsize)


def clear_all_caches(funcs: Tuple[Any, ...]) -> None:
    """Explicit cache reset hook for tests or data version reloads."""
    for fn in funcs:
        if hasattr(fn, "cache_clear"):
            fn.cache_clear()
