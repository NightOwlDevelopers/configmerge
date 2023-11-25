"""configmerge — Hierarchical Config Merger.

Public API surface:

- :func:`configmerge.merger.merge_configs` — parse and merge JSON configs
- :func:`configmerge.diff.diff_configs` — diff two config dicts
- :class:`configmerge.schema.ConfigSchema` — schema-based validation
- :func:`configmerge.loader.load_config` — multi-format config loader
- :class:`configmerge.strategy.MergeStrategy` — merge strategy enum
"""

from configmerge.config import VERSION as __version__

__all__ = ["__version__"]

