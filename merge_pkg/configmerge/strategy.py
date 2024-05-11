"""Merge strategy definitions and dispatch for the configmerge package."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class MergeStrategy(str, Enum):
    """Supported merge strategies for combining two config dictionaries."""

    OVERWRITE = "overwrite"
    KEEP_FIRST = "keep_first"
    DEEP_MERGE = "deep_merge"
    APPEND_LISTS = "append_lists"
    ERROR_ON_CONFLICT = "error_on_conflict"

    @classmethod
    def from_string(cls, value: str) -> "MergeStrategy":
        """Look up a strategy by its string name (case-insensitive)."""
        normalized = value.strip().lower().replace("-", "_")
        for member in cls:
            if member.value == normalized:
                return member
        valid = ", ".join(m.value for m in cls)
        raise ValueError(f"Unknown merge strategy {value!r}. Valid choices: {valid}")


@dataclass
class DeepMergeOptions:
    """Options that fine-tune DEEP_MERGE behaviour."""

    merge_lists: bool = False
    overwrite_scalars: bool = True
    skip_none_values: bool = False
    max_depth: int = 64


class MergeConflictError(Exception):
    """Raised by the ERROR_ON_CONFLICT strategy when a key collision occurs."""

    def __init__(self, key: str, base_value: Any, override_value: Any) -> None:
        self.key = key
        self.base_value = base_value
        self.override_value = override_value
        super().__init__(
            f"Merge conflict at key {key!r}: "
            f"base={base_value!r}, override={override_value!r}"
        )


def _deep_merge(
    base: Dict[str, Any],
    override: Dict[str, Any],
    opts: DeepMergeOptions,
    depth: int = 0,
) -> Dict[str, Any]:
    """Recursively merge *override* into *base* using *opts*."""
    if depth > opts.max_depth:
        base.update(override)
        return base

    for key, val in override.items():
        if opts.skip_none_values and val is None:
            continue
        if key in base:
            base_val = base[key]
            if isinstance(base_val, dict) and isinstance(val, dict):
                _deep_merge(base_val, val, opts, depth + 1)
                continue
            if opts.merge_lists and isinstance(base_val, list) and isinstance(val, list):
                base[key] = base_val + val
                continue
            if opts.overwrite_scalars:
                base[key] = val
        else:
            base[key] = val
    return base


def apply_strategy(
    base: Dict[str, Any],
    override: Dict[str, Any],
    strategy: MergeStrategy,
    deep_opts: Optional[DeepMergeOptions] = None,
) -> Dict[str, Any]:
    """Apply *strategy* to merge *override* into a copy of *base*.

    Returns the merged dictionary.  The original *base* is not modified.

    Raises :class:`MergeConflictError` if strategy is ERROR_ON_CONFLICT and
    a key collision is detected.
    """
    result = copy.deepcopy(base)

    if strategy == MergeStrategy.OVERWRITE:
        result.update(override)

    elif strategy == MergeStrategy.KEEP_FIRST:
        for key, val in override.items():
            if key not in result:
                result[key] = val

    elif strategy == MergeStrategy.DEEP_MERGE:
        opts = deep_opts or DeepMergeOptions()
        _deep_merge(result, copy.deepcopy(override), opts)

    elif strategy == MergeStrategy.APPEND_LISTS:
        for key, val in override.items():
            if key in result and isinstance(result[key], list) and isinstance(val, list):
                result[key] = result[key] + val
            else:
                result[key] = val

    elif strategy == MergeStrategy.ERROR_ON_CONFLICT:
        for key, val in override.items():
            if key in result and result[key] != val:
                raise MergeConflictError(key, result[key], val)
            result[key] = val

    return result


def strategy_description(strategy: MergeStrategy) -> str:
    """Return a human-readable description of what *strategy* does."""
    descriptions: Dict[MergeStrategy, str] = {
        MergeStrategy.OVERWRITE: "Override every key with the value from the override dict.",
        MergeStrategy.KEEP_FIRST: "Retain the base value when a key already exists.",
        MergeStrategy.DEEP_MERGE: "Recursively merge nested dicts; override wins for scalars.",
        MergeStrategy.APPEND_LISTS: "Concatenate lists; override wins for non-list values.",
        MergeStrategy.ERROR_ON_CONFLICT: "Raise an error if any key value differs.",
    }
    return descriptions.get(strategy, "Unknown strategy.")
