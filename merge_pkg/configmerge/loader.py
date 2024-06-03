"""Multi-format config loader and environment-variable overlay for configmerge."""
from __future__ import annotations

import configparser
import io
import json
import os
from typing import Any, Dict, Optional


class LoadError(Exception):
    """Raised when a config file cannot be read or parsed."""

    def __init__(self, message: str, path: Optional[str] = None) -> None:
        self.path = path
        context = f" (path={path!r})" if path else ""
        super().__init__(f"{message}{context}")


class FormatError(LoadError):
    """Raised when the detected or stated file format is invalid."""
    pass


def _load_json(content: str, path: Optional[str] = None) -> Dict[str, Any]:
    """Parse *content* as JSON, raising :class:`FormatError` on failure."""
    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise FormatError(f"Invalid JSON: {exc}", path=path) from exc


def _load_toml(content: str, path: Optional[str] = None) -> Dict[str, Any]:
    """Parse *content* as TOML using the stdlib ``tomllib`` (Python ≥ 3.11).

    Falls back to a minimal line-by-line parser for simple ``key = value``
    files when ``tomllib`` is unavailable.
    """
    try:
        import tomllib  # type: ignore[import]
        return tomllib.loads(content)
    except ImportError:
        pass
    try:
        import tomli  # type: ignore[import]
        return tomli.loads(content)
    except ImportError:
        pass
    return _parse_simple_toml(content, path)


def _parse_simple_toml(content: str, path: Optional[str] = None) -> Dict[str, Any]:
    """Minimal parser for flat ``key = "value"`` TOML-like files."""
    result: Dict[str, Any] = {}
    for lineno, raw in enumerate(content.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise FormatError(
                f"Line {lineno}: expected 'key = value', got {line!r}", path=path
            )
        key, _, raw_val = line.partition("=")
        key = key.strip()
        raw_val = raw_val.strip().strip('"').strip("'")
        result[key] = _coerce_scalar(raw_val)
    return result


def _load_ini(content: str, path: Optional[str] = None) -> Dict[str, Any]:
    """Parse *content* as an INI file.  Each section becomes a nested dict."""
    parser = configparser.ConfigParser()
    try:
        parser.read_string(content)
    except configparser.Error as exc:
        raise FormatError(f"Invalid INI: {exc}", path=path) from exc
    result: Dict[str, Any] = {}
    for section in parser.sections():
        result[section] = {k: _coerce_scalar(v) for k, v in parser.items(section)}
    if parser.defaults():
        result.update({k: _coerce_scalar(v) for k, v in parser.defaults().items()})
    return result


def _coerce_scalar(value: str) -> Any:
    """Try to coerce a string value to int, float, or bool before returning it."""
    low = value.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value


def _detect_format(path: str) -> str:
    """Return the lowercase format identifier inferred from the file extension."""
    ext = os.path.splitext(path)[1].lower()
    mapping = {
        ".json": "json",
        ".toml": "toml",
        ".ini": "ini",
        ".cfg": "ini",
        ".conf": "ini",
    }
    return mapping.get(ext, "json")


def load_config(path: str, fmt: Optional[str] = None) -> Dict[str, Any]:
    """Load a config file from *path*, auto-detecting format from the extension.

    Supported formats: ``json``, ``toml``, ``ini``.  Pass *fmt* to override
    auto-detection.

    Raises :class:`LoadError` if the file cannot be read.
    Raises :class:`FormatError` if parsing fails.
    """
    try:
        with open(path, "r", encoding="utf-8") as fh:
            content = fh.read()
    except OSError as exc:
        raise LoadError(f"Cannot read file: {exc}", path=path) from exc

    detected = fmt or _detect_format(path)

    if detected == "json":
        return _load_json(content, path)
    elif detected == "toml":
        return _load_toml(content, path)
    elif detected == "ini":
        return _load_ini(content, path)
    else:
        raise FormatError(
            f"Unsupported format {detected!r}. Use json, toml, or ini.", path=path
        )


def load_env_overrides(prefix: str, environ: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Read environment variables whose names start with *prefix*.

    Variables are split on ``__`` to build nested keys; values are JSON-decoded
    when possible, otherwise stored as strings.

    Example::

        MYAPP_DATABASE__HOST=db.example.com
        MYAPP_DATABASE__PORT=5432

    With prefix ``MYAPP_`` produces ``{"database": {"host": "db.example.com", "port": 5432}}``.
    """
    if environ is None:
        environ = dict(os.environ)
    result: Dict[str, Any] = {}
    for env_key, env_val in environ.items():
        if not env_key.startswith(prefix):
            continue
        key_path = env_key[len(prefix):].lower().split("__")
        curr = result
        for i, part in enumerate(key_path):
            if i == len(key_path) - 1:
                try:
                    curr[part] = json.loads(env_val)
                except json.JSONDecodeError:
                    curr[part] = env_val
            else:
                if part not in curr or not isinstance(curr[part], dict):
                    curr[part] = {}
                curr = curr[part]
    return result
