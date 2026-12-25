from __future__ import annotations

from typing import Any

import pytest
from poelis_sdk.browser import _PropWrapper
from poelis_sdk.change_tracker import PropertyChangeTracker


class _FakeClient:
    def __init__(self, tracker: PropertyChangeTracker) -> None:
        self._change_tracker: PropertyChangeTracker = tracker


def test_local_edit_raises_and_leaves_state_unchanged() -> None:
    tracker = PropertyChangeTracker(enabled=True)
    prop_id = "prop-1"
    path = "ws.demo_product.draft.demo_property_mass"

    tracker.record_accessed_property(property_path=path, property_name="demo_property_mass", property_id=prop_id)

    raw: dict[str, Any] = {
        "id": prop_id,
        "readableId": "demo_property_mass",
        "value": 10,
    }
    client = _FakeClient(tracker)
    wrapper = _PropWrapper(raw, client=client)

    with pytest.raises(AttributeError, match="change_property\\(\\.\\.\\.\\)"):
        wrapper.value = 20

    assert raw["value"] == 10
    assert wrapper.value == 10

    assert not tracker._changes_this_session  # type: ignore[attr-defined]

