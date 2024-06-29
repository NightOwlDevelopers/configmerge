"""Config diff utilities: compare two config dicts and render the differences."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class ConfigDiff:
    """Represents the difference between a base config and a modified config.

    Attributes:
        added:   Keys present in *modified* but not in *base* (dot-separated paths).
        removed: Keys present in *base* but not in *modified*.
        changed: Keys whose values differ between *base* and *modified*.
    """

    added: Dict[str, Any] = field(default_factory=dict)
    removed: Dict[str, Any] = field(default_factory=dict)
    changed: Dict[str, Tuple[Any, Any]] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """Return *True* when base and modified are identical."""
        return not self.added and not self.removed and not self.changed

    @property
    def total_changes(self) -> int:
        """Total number of differing key paths."""
        return len(self.added) + len(self.removed) + len(self.changed)


def _collect_leaf_paths(
    d: Dict[str, Any],
    prefix: str = "",
    result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Flatten *d* into a dict of dot-separated key paths → leaf values."""
    if result is None:
        result = {}
    for key, val in d.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(val, dict):
            _collect_leaf_paths(val, path, result)
        else:
            result[path] = val
    return result


def diff_configs(base: Dict[str, Any], modified: Dict[str, Any]) -> ConfigDiff:
    """Compute the diff between *base* and *modified*.

    Recursively flattens both configs into dot-separated key paths before
    comparing, so nested changes are reported with their full path.
    """
    base_flat = _collect_leaf_paths(base)
    mod_flat = _collect_leaf_paths(modified)

    added: Dict[str, Any] = {}
    removed: Dict[str, Any] = {}
    changed: Dict[str, Tuple[Any, Any]] = {}

    for path, val in mod_flat.items():
        if path not in base_flat:
            added[path] = val
        elif base_flat[path] != val:
            changed[path] = (base_flat[path], val)

    for path, val in base_flat.items():
        if path not in mod_flat:
            removed[path] = val

    return ConfigDiff(added=added, removed=removed, changed=changed)


def format_diff(diff: ConfigDiff, style: str = "unified") -> str:
    """Render a :class:`ConfigDiff` as a human-readable string.

    Supported *style* values:

    - ``"unified"``  – shows ``+`` for additions, ``-`` for removals, ``~`` for changes.
    - ``"summary"``  – one-line summary of change counts.
    - ``"compact"``  – same as unified but without blank separator lines.
    """
    if style == "summary":
        return (
            f"ConfigDiff: "
            f"+{len(diff.added)} added, "
            f"-{len(diff.removed)} removed, "
            f"~{len(diff.changed)} changed"
        )

    lines: List[str] = []

    for path, val in sorted(diff.added.items()):
        lines.append(f"+ {path}: {val!r}")

    for path, val in sorted(diff.removed.items()):
        lines.append(f"- {path}: {val!r}")

    for path, (old_val, new_val) in sorted(diff.changed.items()):
        if style == "unified":
            lines.append(f"- {path}: {old_val!r}")
            lines.append(f"+ {path}: {new_val!r}")
        else:
            lines.append(f"~ {path}: {old_val!r} → {new_val!r}")

    if not lines:
        return "(no differences)\n"

    separator = "\n" if style == "unified" else ""
    return separator.join(lines) + "\n"


def apply_diff(base: Dict[str, Any], diff: ConfigDiff) -> Dict[str, Any]:
    """Apply *diff* to *base*, producing the modified config.

    This rebuilds the nested structure from the flattened diff paths so
    deeply-nested changes are applied correctly.
    """
    import copy
    result = copy.deepcopy(base)

    def _set_path(d: Dict[str, Any], path: str, val: Any) -> None:
        parts = path.split(".")
        curr = d
        for part in parts[:-1]:
            if part not in curr or not isinstance(curr[part], dict):
                curr[part] = {}
            curr = curr[part]
        curr[parts[-1]] = val

    def _del_path(d: Dict[str, Any], path: str) -> None:
        parts = path.split(".")
        curr = d
        for part in parts[:-1]:
            if part not in curr:
                return
            curr = curr[part]
        curr.pop(parts[-1], None)

    for path, val in diff.added.items():
        _set_path(result, path, val)

    for path in diff.removed:
        _del_path(result, path)

    for path, (_old, new_val) in diff.changed.items():
        _set_path(result, path, new_val)

    return result
