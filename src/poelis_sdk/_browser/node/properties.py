"""Property loading logic for Browser `_Node` (internal)."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from poelis_sdk._api_errors import raise_for_errors
from poelis_sdk.exceptions import HTTPError, NetworkError, PropertyLookupError

from ..props import _PropWrapper
from ..utils import _ambiguous_key_error, _assign_keys, _is_visible_version_property

if TYPE_CHECKING:  # pragma: no cover
    from ..nodes import _Node


class _PropertyKeyNotFound(RuntimeError):
    """The key is not on the searched item. The tree search catches only this and moves on."""


def _filter_visible_version_properties(
    props: List[Dict[str, Any]],
    version_number: Optional[int],
) -> List[Dict[str, Any]]:
    """Hide deleted properties only for versioned browser reads."""

    if version_number is None:
        return props
    return [prop for prop in props if _is_visible_version_property(prop)]


def _sdk_properties_enabled(node: "_Node") -> bool:
    try:
        change_tracker = getattr(node._client, "_change_tracker", None)
        return change_tracker is not None and change_tracker.is_enabled()
    except Exception:
        return False


def _item_properties_gql(
    *,
    use_sdk: bool,
    item_id: str,
    product_id: str | None,
    version_number: int | None,
) -> tuple[str, dict[str, Any], str]:
    """Build a properties GraphQL query shared by list and single-item fetch."""
    query_name = "sdkProperties" if use_sdk else "properties"
    prefix = "Sdk" if use_sdk else ""
    updated = " updatedAt updatedBy" if use_sdk else ""
    formula_extra = (
        " formulaExpression formulaDependencies { id name value displayUnit hierarchyContext { id name } itemId productId }"
        if use_sdk
        else " formulaExpression formulaDependencies { id name value displayUnit itemId productId }"
    )
    selection = (
        f"    __typename\n"
        f"    ... on {prefix}NumericProperty {{ id name readableId deleted category displayUnit numericValue: value parsedValue{updated} }}\n"
        f"    ... on {prefix}FormulaProperty {{ id name readableId deleted numericValue: value parsedValue{formula_extra}{updated} }}\n"
        f"    ... on {prefix}MatrixProperty {{ id name readableId deleted category displayUnit value parsedValue{updated} }}\n"
        f"    ... on {prefix}TextProperty {{ id name readableId deleted value parsedValue{updated} }}\n"
        f"    ... on {prefix}DateProperty {{ id name readableId deleted value{updated} }}\n"
        f"    ... on {prefix}StatusProperty {{ id name readableId deleted value parsedValue{updated} }}\n"
    )

    if version_number is not None and product_id is not None:
        query = (
            f"query SdkItemPropertiesVersion($iid: ID!, $version: VersionInput!) {{\n"
            f"  {query_name}(itemId: $iid, version: $version) {{\n"
            f"{selection}"
            f"  }}\n"
            f"}}"
        )
        variables: dict[str, Any] = {
            "iid": item_id,
            "version": {"productId": product_id, "versionNumber": version_number},
        }
    else:
        query = (
            f"query SdkItemProperties($iid: ID!) {{\n"
            f"  {query_name}(itemId: $iid) {{\n"
            f"{selection}"
            f"  }}\n"
            f"}}"
        )
        variables = {"iid": item_id}
    return query, variables, query_name


def _query_item_properties(
    node: "_Node",
    *,
    item_id: str,
    product_id: str | None,
    version_number: Optional[int],
    use_sdk: bool,
) -> list[dict[str, Any]]:
    query, variables, query_name = _item_properties_gql(
        use_sdk=use_sdk,
        item_id=item_id,
        product_id=product_id,
        version_number=version_number,
    )
    r = node._client._transport.graphql(query, variables)
    r.raise_for_status()
    data = r.json()
    if "errors" in data:
        if use_sdk:
            return _query_item_properties(
                node,
                item_id=item_id,
                product_id=product_id,
                version_number=version_number,
                use_sdk=False,
            )
        raise_for_errors(data)

    props = data.get("data", {}).get(query_name, []) or []
    if not props:
        props = data.get("data", {}).get("properties", []) or []
    return props


def properties(node: "_Node") -> List[Dict[str, Any]]:
    """Return cached properties for an item node."""
    if not node._is_props_cache_stale():
        return node._props_cache or []
    if node._level != "item":
        node._props_cache = []
        node._props_loaded_at = time.time()
        return node._props_cache

    version_number = getattr(node, "_version_number", None)
    anc = node
    pid: Optional[str] = None
    while anc is not None:
        if anc._level == "product":
            pid = anc._id
            break
        anc = anc._parent  # type: ignore[assignment]

    props_data = _query_item_properties(
        node,
        item_id=str(node._id),
        product_id=pid,
        version_number=version_number,
        use_sdk=_sdk_properties_enabled(node),
    )
    node._props_cache = _filter_visible_version_properties(props_data, version_number)
    node._props_loaded_at = time.time()
    return node._props_cache


def props_key_map(node: "_Node") -> Dict[str, Dict[str, Any]]:
    """Map safe keys to property wrappers for item-level attribute access."""
    out: Dict[str, Dict[str, Any]] = {}
    if node._level != "item":
        return out
    props = node._properties()
    keys, node._ambiguous_props = _assign_keys(props)
    for safe, pr in zip(keys, props):
        out[safe] = _PropWrapper(pr, client=node._client)
    return out


def get_property(node: "_Node", key: str) -> "_PropWrapper":
    """Get a property by its key from an item context.

    Implementation moved from `src/poelis_sdk/_browser/node_properties.py` (legacy)
    to fully consolidate node property logic under `src/poelis_sdk/_browser/node/`.

    Note: get_property() is only available on item nodes. For product or version nodes,
    navigate to an item first, e.g., product.baseline.<item>.get_property() or
    version.<item>.get_property().
    """
    if node._level == "product":
        raise AttributeError(
            "get_property() is not available on product nodes. "
            "Use product.baseline.<item>.get_property() or product.draft.<item>.get_property() instead."
        )

    if node._level == "version":
        raise AttributeError(
            "get_property() is not available on version nodes. "
            "Use version.<item>.get_property() instead to access properties from items in this version."
        )

    return get_property_from_item_tree(node, key)


def get_property_from_item_tree(
    node: "_Node",
    readable_id: str,
    *,
    search_descendants: bool = True,
) -> "_PropWrapper":
    """Search for a property starting from an item node, depth first.

    When ``search_descendants`` is False, only the given item is searched. Items and
    their properties are read through the node caches, so a repeated search within the
    cache TTL sends no requests.
    """
    anc = node
    while anc is not None and anc._level != "product":
        anc = anc._parent  # type: ignore[assignment]
    if anc is None or not anc._id:
        raise RuntimeError("Cannot determine product ID for item node")

    try:
        wrapper = _search_item(node, readable_id, search_descendants, visited=set(), depth=0)
    except _PropertyKeyNotFound as exc:
        raise RuntimeError(str(exc)) from None

    if node._client is not None:
        try:
            change_tracker = getattr(node._client, "_change_tracker", None)
            if change_tracker is not None and change_tracker.is_enabled():
                property_path = node._build_path(readable_id)
                if property_path:
                    prop_name = (
                        getattr(wrapper, "_raw", {}).get("readableId")
                        or getattr(wrapper, "_raw", {}).get("name")
                        or readable_id
                    )
                    prop_id = getattr(wrapper, "_raw", {}).get("id")
                    change_tracker.record_accessed_property(property_path, prop_name, prop_id)
        except Exception:
            pass
    return wrapper


def _search_item(
    item: "_Node",
    readable_id: str,
    search_descendants: bool,
    *,
    visited: set[str],
    depth: int,
    max_depth: int = 500,
) -> "_PropWrapper":
    if not item._id or item._id in visited or depth > max_depth:
        raise _PropertyKeyNotFound(f"Property with key '{readable_id}' not found in item tree")
    visited.add(item._id)

    try:
        props = item._properties()
    except (HTTPError, NetworkError):
        # API and network errors keep their own type (NotFoundError,
        # UnauthorizedError, ServerError, ...) so callers may catch them by type.
        raise
    except Exception as exc:
        raise PropertyLookupError(
            f"Could not read the properties of item '{item._id}' while looking up '{readable_id}': {exc}"
        ) from exc

    matches = [prop for prop in props if prop.get("readableId") == readable_id]
    if len(matches) > 1:
        raise _ambiguous_key_error("properties", readable_id, matches, item._version_number)
    if matches:
        return _PropWrapper(matches[0], client=item._client)

    if search_descendants:
        if item._is_children_cache_stale():
            item._load_children()
        for child in item._children_cache.values():
            try:
                return _search_item(
                    child, readable_id, True, visited=visited, depth=depth + 1, max_depth=max_depth
                )
            except _PropertyKeyNotFound:
                continue

    raise _PropertyKeyNotFound(f"Property with key '{readable_id}' not found in item tree")
