"""Exception hierarchy for the configmerge package."""
from __future__ import annotations
from typing import Optional


class ConfigMergeError(Exception):
    """Base exception for all configmerge errors."""

    def __init__(self, message: str = "") -> None:
        self.message = message
        super().__init__(message)

    def __str__(self) -> str:
        return self.message

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.message!r})"


class ConflictError(ConfigMergeError):
    """Raised when a merge conflict is detected under the ERROR_ON_CONFLICT strategy."""

    def __init__(self, key: str, base_value: object = None, override_value: object = None) -> None:
        self.key = key
        self.base_value = base_value
        self.override_value = override_value
        msg = (
            f"Merge conflict at key {key!r}: "
            f"base={base_value!r}, override={override_value!r}"
        )
        super().__init__(msg)


class SchemaError(ConfigMergeError):
    """Raised when a config dict fails schema validation."""

    def __init__(self, message: str, errors: Optional[list] = None) -> None:
        self.validation_errors = errors or []
        super().__init__(message)


class LoadError(ConfigMergeError):
    """Raised when a config file cannot be read or its format cannot be parsed."""

    def __init__(self, message: str, path: Optional[str] = None) -> None:
        self.path = path
        context = f" (path={path!r})" if path else ""
        super().__init__(f"{message}{context}")


class FormatError(LoadError):
    """Raised when auto-detected or specified format parsing fails."""
    pass

