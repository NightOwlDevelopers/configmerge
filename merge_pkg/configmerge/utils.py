"""Output-formatting and general utility helpers for configmerge."""
from __future__ import annotations

import json
from typing import Any, Dict, List


def format_output(data: Dict[str, Any]) -> str:
    """Serialize *data* to pretty-printed JSON with a trailing newline."""
    return json.dumps(data, indent=2) + "\n"


def format_output_compact(data: Dict[str, Any]) -> str:
    """Serialize *data* to compact (single-line) JSON with a trailing newline."""
    return json.dumps(data, separators=(",", ":")) + "\n"


def pretty_key_list(keys: List[str], indent: int = 2) -> str:
    """Return a bulleted list of *keys* suitable for CLI output."""
    prefix = " " * indent + "• "
    return "\n".join(prefix + k for k in sorted(keys)) + "\n"


def truncate_value(value: Any, max_length: int = 60) -> str:
    """Return a truncated string representation of *value*."""
    s = repr(value)
    if len(s) <= max_length:
        return s
    return s[: max_length - 1] + "…"


def deep_key_count(d: Dict[str, Any]) -> int:
    """Count all leaf keys in a nested dict."""
    total = 0
    for v in d.values():
        if isinstance(v, dict):
            total += deep_key_count(v)
        else:
            total += 1
    return total


def mask_sensitive(config: Dict[str, Any], sensitive_keys: List[str]) -> Dict[str, Any]:
    """Return a copy of *config* with values for *sensitive_keys* replaced by '***'."""
    import copy
    result = copy.deepcopy(config)
    lc_sensitive = {k.lower() for k in sensitive_keys}
    def _mask(d: Dict[str, Any]) -> None:
        for k in list(d):
            if k.lower() in lc_sensitive:
                d[k] = "***"
            elif isinstance(d[k], dict):
                _mask(d[k])
    _mask(result)
    return result

