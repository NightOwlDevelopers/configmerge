"""Recursive dictionary-merging helpers for configmerge."""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional


def merge_dicts(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively merge *override* into *base* (in-place) and return *base*.

    For keys present in both dicts:
    - If both values are dicts, recurse.
    - Otherwise the override value wins.
    """
    for k, v in override.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            merge_dicts(base[k], v)
        else:
            base[k] = v
    return base


def merge_dicts_shallow(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Shallow merge: override values replace base values without recursing."""
    result = dict(base)
    result.update(override)
    return result


def merge_dicts_keep_first(
    base: Dict[str, Any], override: Dict[str, Any]
) -> Dict[str, Any]:
    """Merge *override* into *base*, but keep the existing value for any key that
    already exists in *base*."""
    for k, v in override.items():
        if k not in base:
            base[k] = v
    return base


def flatten_dict(
    d: Dict[str, Any], prefix: str = "", sep: str = "."
) -> Dict[str, Any]:
    """Flatten nested dicts into a single-level dict with *sep*-joined keys."""
    items: Dict[str, Any] = {}
    for k, v in d.items():
        full_key = f"{prefix}{sep}{k}" if prefix else k
        if isinstance(v, dict):
            items.update(flatten_dict(v, full_key, sep))
        else:
            items[full_key] = v
    return items


def unflatten_dict(flat: Dict[str, Any], sep: str = ".") -> Dict[str, Any]:
    """Reconstruct a nested dict from a flat one with *sep*-joined keys."""
    result: Dict[str, Any] = {}
    for path, val in flat.items():
        parts = path.split(sep)
        curr = result
        for part in parts[:-1]:
            if part not in curr or not isinstance(curr[part], dict):
                curr[part] = {}
            curr = curr[part]
        curr[parts[-1]] = val
    return result


def filter_keys(
    d: Dict[str, Any], predicate: Callable[[str, Any], bool]
) -> Dict[str, Any]:
    """Return a new dict containing only entries for which *predicate* returns True."""
    return {k: v for k, v in d.items() if predicate(k, v)}

