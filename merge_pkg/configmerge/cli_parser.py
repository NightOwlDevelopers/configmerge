"""Argument parsing for the configmerge CLI.

Provides both a legacy flat-flag interface (``--base`` / ``--overrides``) and
explicit subcommands: ``diff`` and ``validate``.
"""
import argparse
from configmerge.config import APP_NAME, APP_DESC, OUTPUT_FORMATS


def _add_format_arg(parser: argparse.ArgumentParser) -> None:
    """Attach a ``--format`` option to *parser*."""
    parser.add_argument(
        "--format",
        choices=["json", "text", "compact"],
        default="json",
        metavar="{json,text,compact}",
        help="Output format (default: json)",
    )


def _build_parser() -> argparse.ArgumentParser:
    """Construct and return the top-level argument parser."""
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description=APP_DESC,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s 1.0.0",
    )

    # Legacy / default merge mode (no subcommand)
    parser.add_argument(
        "--base",
        default="-",
        help="Base JSON file path or - for stdin (default: -)",
    )
    parser.add_argument(
        "--overrides",
        default=None,
        help="Comma-separated list of override JSON file paths",
    )
    parser.add_argument(
        "--strategy",
        default="deep_merge",
        metavar="STRATEGY",
        help=(
            "Merge strategy: overwrite, keep_first, deep_merge, "
            "append_lists, error_on_conflict (default: deep_merge)"
        ),
    )
    parser.add_argument(
        "--env-prefix",
        default="CONF_",
        metavar="PREFIX",
        help="Environment variable prefix for overrides (default: CONF_)",
    )
    _add_format_arg(parser)

    subparsers = parser.add_subparsers(dest="subcommand", metavar="<subcommand>")

    # ---- diff subcommand ----
    p_diff = subparsers.add_parser(
        "diff",
        help="Show the differences between two config files",
        description="Compare two JSON config files and display their differences.",
    )
    p_diff.add_argument("--base", required=True, help="Base config file path")
    p_diff.add_argument("--modified", required=True, help="Modified config file path")
    p_diff.add_argument(
        "--diff-style",
        choices=["unified", "compact", "summary"],
        default="unified",
        help="Diff rendering style (default: unified)",
    )
    _add_format_arg(p_diff)

    # ---- validate subcommand ----
    p_val = subparsers.add_parser(
        "validate",
        help="Validate a config file against a JSON schema spec",
        description="Load a config and check it against a schema definition.",
    )
    p_val.add_argument("--config", required=True, help="Config file path to validate")
    p_val.add_argument(
        "--schema",
        required=True,
        help="Path to a JSON file describing the schema (field→spec dict)",
    )
    p_val.add_argument(
        "--apply-defaults",
        action="store_true",
        default=False,
        help="Fill in missing optional fields with their default values",
    )
    _add_format_arg(p_val)

    return parser


def parse_args(argv=None):
    """Parse *argv* (defaults to sys.argv) and return a :class:`argparse.Namespace`."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    return args
