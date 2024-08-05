"""Package-level configuration constants for configmerge."""

VERSION = "1.0.0"
APP_NAME = "configmerge"
APP_DESC = "Hierarchical Config Merger CLI"
ENV_PREFIX = "CONF_"

DEFAULT_OUTPUT_FORMAT = "json"
MAX_NESTING_DEPTH = 64
SUPPORTED_FORMATS = frozenset(["json", "toml", "ini"])
OUTPUT_FORMATS = frozenset(["json", "text", "compact"])
SUBCOMMANDS = frozenset(["merge", "diff", "validate"])

SENSITIVE_KEY_PATTERNS = frozenset(["password", "secret", "token", "key", "credential"])

