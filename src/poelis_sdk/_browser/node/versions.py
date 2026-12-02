"""Product version helper methods for Browser `_Node` (internal)."""

from __future__ import annotations

from typing import TYPE_CHECKING, List

from ..props import _NodeList
from .version_cache import _get_product_versions

if TYPE_CHECKING:  # pragma: no cover
    from ..nodes import _Node


def get_version_names(node: "_Node") -> List[str]:
    """Return a list of version names (v1, v2, ...) for product nodes."""
    if node._level != "product":
        return []

    version_names: List[str] = []
    try:
        for v in _get_product_versions(node):
            version_number = getattr(v, "version_number", None)
            if version_number is not None:
                version_names.append(f"v{version_number}")
    except Exception:
        pass

    return version_names


def list_product_versions(node: "_Node") -> "_NodeList":
    """Return product versions as a list-like object with `.names`."""
    if node._level != "product":
        return _NodeList([], [])

    items = []
    names: List[str] = []

    items.append(node._version_node(None))
    names.append("draft")

    try:
        for v in _get_product_versions(node):
            version_number = getattr(v, "version_number", None)
            if version_number is None:
                continue
            items.append(node._version_node(version_number))
            names.append(f"v{version_number}")
    except Exception:
        pass

    return _NodeList(items, names)


def get_version(node: "_Node", version_name: str) -> "_Node":
    """Return a version node by title/name for product nodes."""
    if node._level != "product":
        raise AttributeError("get_version() method is only available on product nodes")

    try:
        versions = _get_product_versions(node)

        search_term = version_name.strip().lower()

        for v in versions:
            title = getattr(v, "title", None)
            if title and title.strip().lower() == search_term:
                version_number = getattr(v, "version_number", None)
                if version_number is not None:
                    return node._version_node(version_number)

        for v in versions:
            title = getattr(v, "title", None)
            if title and search_term in title.strip().lower():
                version_number = getattr(v, "version_number", None)
                if version_number is not None:
                    return node._version_node(version_number)

        if search_term.startswith("v"):
            try:
                version_num = int(search_term[1:])
                for v in versions:
                    version_number = getattr(v, "version_number", None)
                    if version_number == version_num:
                        return node._version_node(version_number)
            except ValueError:
                pass
        else:
            try:
                version_num = int(search_term)
                for v in versions:
                    version_number = getattr(v, "version_number", None)
                    if version_number == version_num:
                        return node._version_node(version_number)
            except ValueError:
                pass

        available_titles = [getattr(v, "title", f"v{getattr(v, 'version_number', '?')}") for v in versions]
        raise ValueError(
            f"No version found matching '{version_name}'. "
            f"Available versions: {', '.join(available_titles)}"
        )
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError(f"Error retrieving versions: {e}")
