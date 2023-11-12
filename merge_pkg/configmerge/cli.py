"""Command-line entry point for the configmerge tool."""
import sys
import json
from typing import List

from configmerge.errors import ConfigMergeError
from configmerge.cli_parser import parse_args
from configmerge.merger import merge_configs
from configmerge.utils import format_output, format_output_compact


def _read_file_or_stdin(path: str) -> str:
    """Read and return file contents, using stdin when *path* is ``'-'``."""
    if path == "-":
        return sys.stdin.read()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except OSError as exc:
        raise ConfigMergeError(f"Could not read file '{path}': {exc}") from exc


def _resolve_format(args) -> str:
    return getattr(args, "format", "json") or "json"


def _cmd_merge(args) -> None:
    """Execute the default merge command."""
    base_str = _read_file_or_stdin(args.base)

    overrides: List[str] = []
    if args.overrides:
        paths = [p.strip() for p in args.overrides.split(",") if p.strip()]
        for p in paths:
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    overrides.append(fh.read())
            except OSError as exc:
                raise ConfigMergeError(f"Could not read override file {p}: {exc}") from exc

    merged = merge_configs(base_str, overrides)

    fmt = _resolve_format(args)
    if fmt == "compact":
        sys.stdout.write(format_output_compact(merged))
    else:
        sys.stdout.write(format_output(merged))


def _cmd_diff(args) -> None:
    """Execute the ``diff`` subcommand."""
    from configmerge.diff import diff_configs, format_diff
    from configmerge.loader import load_config

    try:
        base_cfg = load_config(args.base)
    except Exception as exc:
        raise ConfigMergeError(f"Cannot load base config: {exc}") from exc

    try:
        mod_cfg = load_config(args.modified)
    except Exception as exc:
        raise ConfigMergeError(f"Cannot load modified config: {exc}") from exc

    diff = diff_configs(base_cfg, mod_cfg)
    style = getattr(args, "diff_style", "unified")
    fmt = _resolve_format(args)

    if fmt == "json":
        output = {
            "added": diff.added,
            "removed": diff.removed,
            "changed": {k: {"from": v[0], "to": v[1]} for k, v in diff.changed.items()},
            "total_changes": diff.total_changes,
        }
        sys.stdout.write(format_output(output))
    else:
        sys.stdout.write(format_diff(diff, style=style))


def _cmd_validate(args) -> None:
    """Execute the ``validate`` subcommand."""
    from configmerge.schema import ConfigSchema, validate, format_errors, is_valid
    from configmerge.loader import load_config

    try:
        config = load_config(args.config)
    except Exception as exc:
        raise ConfigMergeError(f"Cannot load config: {exc}") from exc

    try:
        with open(args.schema, "r", encoding="utf-8") as fh:
            schema_data = json.load(fh)
    except OSError as exc:
        raise ConfigMergeError(f"Cannot read schema file: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigMergeError(f"Invalid schema JSON: {exc}") from exc

    schema = ConfigSchema.from_dict(schema_data)

    if getattr(args, "apply_defaults", False):
        config = schema.apply_defaults(config)

    errors = validate(config, schema)
    fmt = _resolve_format(args)

    if fmt == "json":
        output = {
            "valid": len(errors) == 0,
            "error_count": len(errors),
            "errors": [{"path": e.path, "message": e.message} for e in errors],
        }
        sys.stdout.write(format_output(output))
    else:
        if not errors:
            sys.stdout.write("Config is valid.\n")
        else:
            sys.stdout.write(format_errors(errors))
            sys.exit(1)


def main() -> None:
    """Parse arguments and dispatch to the appropriate command handler."""
    try:
        args = parse_args()

        subcmd = getattr(args, "subcommand", None)
        if subcmd == "diff":
            _cmd_diff(args)
        elif subcmd == "validate":
            _cmd_validate(args)
        else:
            _cmd_merge(args)

        sys.exit(0)

    except ConfigMergeError as exc:
        sys.stderr.write(f"configmerge: error: {exc}\n")
        sys.exit(1)
    except Exception as exc:
        sys.stderr.write(f"configmerge: error: {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
