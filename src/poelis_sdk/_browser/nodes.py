"""Re-exports `_Node` so internal modules can keep importing from `poelis_sdk._browser.nodes`."""

from __future__ import annotations

from .node.core import _Node as _Node

__all__ = ["_Node"]

