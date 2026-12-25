"""Dot-path browser for Poelis SDK, re-exported from ``poelis_sdk._browser`` for backwards compatibility."""

from __future__ import annotations

from ._browser.public import Browser as Browser

# Completion helper (kept importable for compatibility, even if typically used
# indirectly via Browser auto-installation).
from ._browser.completion import enable_dynamic_completion as enable_dynamic_completion

# Internal types historically imported by tests / advanced users.
from ._browser.nodes import _Node as _Node
from ._browser.props import _NodeList as _NodeList
from ._browser.props import _PropsNode as _PropsNode
from ._browser.props import _PropWrapper as _PropWrapper

# Internal helpers kept for compatibility with previous module-level symbols.
from ._browser.utils import _safe_key as _safe_key

__all__ = [
    "Browser",
    "enable_dynamic_completion",
    "_Node",
    "_NodeList",
    "_PropsNode",
    "_PropWrapper",
    "_safe_key",
]
