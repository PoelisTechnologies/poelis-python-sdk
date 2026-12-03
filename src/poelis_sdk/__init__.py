"""Poelis Python SDK public exports.

Exposes the primary client and resolves the package version from installed
metadata so it stays in sync with ``pyproject.toml`` without manual edits.
"""

from ._version import __version__
from .client import PoelisClient
from .instants import format_instant
from .logging import configure_logging, debug_logging, get_logger, quiet_logging, verbose_logging
from .matlab_facade import PoelisMatlab

__all__ = [
    "PoelisClient",
    "PoelisMatlab",
    "__version__",
    "configure_logging",
    "quiet_logging",
    "verbose_logging",
    "debug_logging",
    "format_instant",
    "get_logger",
]
