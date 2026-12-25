from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from poelis_sdk._item_filter import parent_item_filter_id

from ..utils import _is_visible_in_version

if TYPE_CHECKING:  # pragma: no cover
    from ..nodes import _Node


def _list_draft_items(
    node: "_Node",
    *,
    product_id: str,
    root_only: bool | None = None,
    parent_item_id: str | None = None,
) -> list[dict[str, Any]]:
    return list(
        node._client.items.iter_all_by_product(
            product_id=product_id,
            root_only=root_only,
            parent_item_id=parent_item_id,
        )
    )


def _list_versioned_items(
    node: "_Node",
    *,
    product_id: str,
    version_number: int,
    root_only: bool | None = None,
    parent_item_id: str | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in node._client.versions.iter_items(
        product_id=product_id,
        version_number=version_number,
        root_only=root_only,
        parent_item_id=parent_item_id,
    ):
        if _is_visible_in_version(item):
            rows.append(item)
    return rows


def _direct_child_rows(
    rows: list[dict[str, Any]],
    *,
    parent_node_id: str,
    parent_draft_id: str | None = None,
) -> list[dict[str, Any]]:
    """Keep only direct children; parentItemId filter also returns the parent row."""
    parent_ids = {str(parent_node_id)}
    if parent_draft_id:
        parent_ids.add(str(parent_draft_id))
    children: list[dict[str, Any]] = []
    for row in rows:
        if str(row.get("id")) in parent_ids:
            continue
        parent_id = row.get("parentId")
        if parent_id is not None and str(parent_id) in parent_ids:
            children.append(row)
    return children


def _node_parent_filter_id(node: "_Node") -> str:
    if node._version_number is not None:
        return str(node._id)
    return parent_item_filter_id(
        node_id=str(node._id),
        draft_item_id=getattr(node, "_draft_item_id", None),
    )


def _product_id(node: "_Node") -> Optional[str]:
    anc: Optional["_Node"] = node
    while anc is not None:
        if anc._level == "product":
            return anc._id
        anc = anc._parent
    return None
