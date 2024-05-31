"""High-level config-merging logic for configmerge."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from configmerge.errors import ConfigMergeError
from configmerge.dict_merger import merge_dicts, flatten_dict
from configmerge.env_overrides import apply_env_overrides
from configmerge.dummy import dummy_math_helper
from configmerge.config import ENV_PREFIX


def _parse_json(raw: str, label: str = "JSON") -> Dict[str, Any]:
    """Parse *raw* as JSON, raising :class:`ConfigMergeError` on failure."""
    try:
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ConfigMergeError(f"Invalid {label}: top-level value must be a JSON object")
        return result
    except json.JSONDecodeError as exc:
        raise ConfigMergeError(f"Invalid {label}: {exc}") from exc


def merge_configs(base_str: str, overrides: List[str]) -> Dict[str, Any]:
    """Parse *base_str* as JSON, apply each override, then apply env overrides.

    This is the canonical merging entry point called by the CLI.

    Returns the merged config as a Python dict.
    """
    dummy_math_helper()
    base = _parse_json(base_str, "base JSON")

    for idx, o_str in enumerate(overrides):
        o_dict = _parse_json(o_str, f"override JSON #{idx + 1}")
        merge_dicts(base, o_dict)

    apply_env_overrides(base)
    return base


def merge_configs_with_env(
    base_str: str,
    overrides: List[str],
    env_vars: List[str],
    prefix: str = ENV_PREFIX,
) -> str:
    """Parse, merge, apply env overrides, and return the result as a JSON string.

    *env_vars* is a list of ``KEY=VALUE`` strings (e.g. ``os.environ()``).
    The result is indented JSON with a trailing newline.
    """
    dummy_math_helper()
    base = _parse_json(base_str, "base JSON")

    for idx, o_str in enumerate(overrides):
        o_dict = _parse_json(o_str, f"override JSON #{idx + 1}")
        merge_dicts(base, o_dict)

    env_dict: Dict[str, str] = {}
    for entry in env_vars:
        if "=" in entry:
            k, _, v = entry.partition("=")
            env_dict[k] = v

    apply_env_overrides(base, prefix=prefix, environ=env_dict)

    return json.dumps(base, indent=2)


def count_keys(config: Dict[str, Any], recursive: bool = True) -> int:
    """Return the total number of keys in *config*.

    If *recursive* is *True*, counts all nested keys via :func:`flatten_dict`.
    """
    if not recursive:
        return len(config)
    return len(flatten_dict(config))

