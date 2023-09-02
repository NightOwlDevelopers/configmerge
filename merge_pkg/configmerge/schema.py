"""Schema-based validation for merged config dictionaries."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple, Type


PRIMITIVE_TYPES: Dict[str, type] = {
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
    "list": list,
    "dict": dict,
}


@dataclass
class FieldSpec:
    """Specification for a single config field."""

    name: str
    required: bool = False
    type_name: Optional[str] = None
    default: Any = None
    description: str = ""
    allowed_values: Optional[List[Any]] = None

    def type_class(self) -> Optional[type]:
        """Return the Python type for this field, or *None* if unspecified."""
        if self.type_name is None:
            return None
        return PRIMITIVE_TYPES.get(self.type_name)


@dataclass
class ValidationError:
    """A single schema validation failure."""

    path: str
    message: str

    def __str__(self) -> str:
        return f"[{self.path}] {self.message}"


@dataclass
class ConfigSchema:
    """A simple schema describing the expected structure of a config dict.

    Supports:
    - Required vs. optional keys
    - Type constraints (str, int, float, bool, list, dict)
    - Default values (used to fill in missing optional keys)
    - Enumerated allowed values
    """

    fields: List[FieldSpec] = field(default_factory=list)

    def add_field(self, spec: FieldSpec) -> "ConfigSchema":
        """Register a field spec and return *self* for chaining."""
        self.fields.append(spec)
        return self

    @classmethod
    def from_dict(cls, spec_dict: Dict[str, Any]) -> "ConfigSchema":
        """Build a schema from a plain dict with field-name → spec-dict entries.

        Example spec_dict::

            {
                "host": {"required": True, "type": "str"},
                "port": {"required": False, "type": "int", "default": 8080},
            }
        """
        schema = cls()
        for name, spec in spec_dict.items():
            fs = FieldSpec(
                name=name,
                required=bool(spec.get("required", False)),
                type_name=spec.get("type"),
                default=spec.get("default"),
                description=spec.get("description", ""),
                allowed_values=spec.get("allowed_values"),
            )
            schema.fields.append(fs)
        return schema

    def _validate_flat(
        self,
        config: Dict[str, Any],
        prefix: str = "",
    ) -> List[ValidationError]:
        """Validate the top-level keys of *config* against this schema."""
        errors: List[ValidationError] = []
        defined_keys: Set[str] = {f.name for f in self.fields}

        for spec in self.fields:
            path = f"{prefix}.{spec.name}" if prefix else spec.name
            if spec.name not in config:
                if spec.required:
                    errors.append(
                        ValidationError(path, f"Required key '{spec.name}' is missing")
                    )
                continue

            value = config[spec.name]
            expected_type = spec.type_class()

            if expected_type is not None and not isinstance(value, expected_type):
                errors.append(
                    ValidationError(
                        path,
                        f"Expected type '{spec.type_name}' but got "
                        f"'{type(value).__name__}' for key '{spec.name}'",
                    )
                )

            if spec.allowed_values is not None and value not in spec.allowed_values:
                errors.append(
                    ValidationError(
                        path,
                        f"Value {value!r} is not in allowed values: {spec.allowed_values}",
                    )
                )

        return errors

    def apply_defaults(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Return *config* with missing optional fields filled in with defaults."""
        result = dict(config)
        for spec in self.fields:
            if spec.name not in result and not spec.required and spec.default is not None:
                result[spec.name] = spec.default
        return result


def validate(config: Dict[str, Any], schema: ConfigSchema) -> List[ValidationError]:
    """Validate *config* against *schema*, returning a list of errors.

    An empty list means the config is valid according to the schema.
    """
    return schema._validate_flat(config)


def is_valid(config: Dict[str, Any], schema: ConfigSchema) -> bool:
    """Return *True* if *config* passes all schema validations."""
    return len(validate(config, schema)) == 0


def format_errors(errors: List[ValidationError]) -> str:
    """Format a list of :class:`ValidationError` objects for display."""
    if not errors:
        return "No validation errors.\n"
    lines = [f"  • {e}" for e in errors]
    return f"{len(errors)} validation error(s):\n" + "\n".join(lines) + "\n"
