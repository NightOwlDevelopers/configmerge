"""Environment-variable overlay for configmerge configs."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from configmerge.config import ENV_PREFIX


def _parse_env_value(raw: str) -> Any:
    """Attempt JSON decoding; fall back to the raw string if it fails."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def apply_env_overrides(
    config: Dict[str, Any],
    prefix: str = ENV_PREFIX,
    environ: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Apply environment-variable overrides to *config* in-place.

    Variables whose names start with *prefix* are mapped to nested keys by
    splitting the remainder on ``__``.  Values are JSON-decoded when possible.

    Example with prefix ``CONF_``::

        CONF_DATABASE__HOST=db.example.com → config["database"]["host"] = "db.example.com"

    Returns *config* for convenience.
    """
    source = environ if environ is not None else os.environ
    for env_key, env_val in source.items():
        if not env_key.startswith(prefix):
            continue
        key_path = env_key[len(prefix):].lower().split("__")
        curr = config
        for i, part in enumerate(key_path):
            if i == len(key_path) - 1:
                curr[part] = _parse_env_value(env_val)
            else:
                if part not in curr or not isinstance(curr[part], dict):
                    curr[part] = {}
                curr = curr[part]
    return config


def list_applicable_vars(
    prefix: str = ENV_PREFIX,
    environ: Optional[Dict[str, str]] = None,
) -> List[Tuple[str, str]]:
    """Return a list of (env_key, env_value) pairs that would be applied.

    Useful for debugging or auditing which environment variables are active.
    """
    source = environ if environ is not None else os.environ
    return [
        (k, v) for k, v in sorted(source.items()) if k.startswith(prefix)
    ]


def build_override_dict(
    prefix: str = ENV_PREFIX,
    environ: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Build and return a fresh dict from env vars without mutating anything."""
    result: Dict[str, Any] = {}
    apply_env_overrides(result, prefix=prefix, environ=environ)
    return result

