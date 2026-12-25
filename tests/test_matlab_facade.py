from __future__ import annotations

import json
from typing import Any, Dict, Optional

import httpx
import pytest

from poelis_sdk.matlab_facade import PoelisMatlab


class _MockTransport(httpx.BaseTransport):
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:  # type: ignore[override]
        self.requests.append(request)
        def _response(data: Dict[str, Any], status_code: int = 200) -> httpx.Response:
            return httpx.Response(status_code, json=data, request=request)

        if request.method == "POST" and request.url.path == "/v1/graphql":
            payload = json.loads(request.content.decode("utf-8"))
            query: str = payload.get("query", "")
            vars: Dict[str, Any] = payload.get("variables", {})

            if "workspaces(" in query:
                data = {
                    "data": {
                        "workspaces": [
                            {"id": "w1", "orgId": "o", "name": "uh2", "projectLimit": 10},
                        ]
                    }
                }
                return _response(data)

            if "products(" in query:
                assert vars.get("ws") == "w1"
                data = {
                    "data": {
                        "products": [
                            {
                                "id": "p1",
                                "name": "Widget Pro",
                                "workspaceId": "w1",
                                "code": "WP",
                                "description": "",
                            },
                        ]
                    }
                }
                return _response(data)

            if "items(productId:" in query and "parentItemId" not in query and "sdkItems(" not in query:
                assert vars.get("pid") == "p1"
                data = {
                    "data": {
                        "items": [
                            {
                                "id": "i1",
                                "name": "Gadget A",
                                "code": "GA",
                                "description": "",
                                "productId": "p1",
                                "parentId": None,
                                "position": 1,
                            },
                        ]
                    }
                }
                return _response(data)

            if "properties(itemId:" in query or "sdkProperties(itemId:" in query:
                item_id = vars.get("iid")
                is_sdk = "sdkProperties(itemId:" in query
                is_versioned = "version:" in query
                if item_id == "i1":
                    props = [
                        {
                            "__typename": "NumericProperty",
                            "id": "p2",
                            "name": "Mass",
                            "readableId": "demo_property_mass",
                            "category": "Mass",
                            "displayUnit": "kg",
                            "value": "10.5",
                            "parsedValue": 10.5,
                            "deleted": False,
                        },
                        {
                            "__typename": "TextProperty",
                            "id": "p3",
                            "name": "Color",
                            "readableId": "Color",
                            "value": "Red",
                            "parsedValue": "Red",
                            "deleted": False,
                        },
                    ]
                    if is_sdk and is_versioned:
                        props.append(
                            {
                                "__typename": "TextProperty",
                                "id": "p_deleted_version",
                                "name": "Deleted Version Property",
                                "readableId": "deleted_version_property",
                                "value": "Hidden",
                                "parsedValue": "Hidden",
                                "deleted": True,
                            }
                        )
                    data = {"data": {"properties": props, "sdkProperties": props} if is_sdk else {"properties": props}}
                    return _response(data)
                elif item_id == "i2":
                    props = [
                        {
                            "__typename": "NumericProperty",
                            "id": "p_child",
                            "name": "Mass",
                            "readableId": "demo_property_mass",
                            "category": "Mass",
                            "displayUnit": "kg",
                            "value": "10.5",
                            "parsedValue": 10.5,
                            "deleted": False,
                        },
                    ]
                    data = {"data": {"properties": props, "sdkProperties": props} if is_sdk else {"properties": props}}
                    return _response(data)
                elif item_id == "i3":
                    props = [
                        {
                            "__typename": "NumericProperty",
                            "id": "p_deleted",
                            "name": "Mass",
                            "readableId": "demo_property_mass",
                            "category": "Mass",
                            "displayUnit": "kg",
                            "value": "99.0",
                            "parsedValue": 99.0,
                            "deleted": False,
                        },
                    ]
                    data = {"data": {"properties": props, "sdkProperties": props} if is_sdk else {"properties": props}}
                    return _response(data)
                else:
                    data = {"data": {"properties": [], "sdkProperties": []} if is_sdk else {"properties": []}}
                    return _response(data)

            if "productVersions(" in query:
                assert vars.get("pid") == "p1"
                data = {
                    "data": {
                        "productVersions": [
                            {
                                "productId": "p1",
                                "versionNumber": 1,
                                "title": "version 1",
                                "description": "First version",
                                "createdAt": "2024-01-01T00:00:00Z",
                            },
                        ]
                    }
                }
                return _response(data)

            if ("sdkItems(productId:" in query and "version:" in query) or ("items(productId:" in query and "version:" in query):
                assert vars.get("pid") == "p1"
                data = {
                    "data": {
                        "sdkItems": [
                            {
                                "id": "i1",
                                "name": "Gadget A",
                                "readableId": "gadget_a",
                                "productId": "p1",
                                "parentId": None,
                                "position": 1,
                                "deleted": False,
                            },
                            {
                                "id": "i_deleted",
                                "name": "Deleted Item",
                                "readableId": "deleted_item",
                                "productId": "p1",
                                "parentId": None,
                                "position": 99,
                                "deleted": True,
                            },
                            {
                                "id": "i3",
                                "name": "Deleted Child",
                                "readableId": "deleted_child",
                                "productId": "p1",
                                "parentId": "i1",
                                "position": 0,
                                "deleted": True,
                            },
                            {
                                "id": "i2",
                                "name": "Child Item",
                                "readableId": "child_item",
                                "productId": "p1",
                                "parentId": "i1",
                                "position": 1,
                                "deleted": False,
                            },
                        ],
                        "items": [
                            {
                                "id": "i1",
                                "name": "Gadget A",
                                "readableId": "gadget_a",
                                "productId": "p1",
                                "parentId": None,
                                "position": 1,
                                "deleted": False,
                            },
                            {
                                "id": "i_deleted",
                                "name": "Deleted Item",
                                "readableId": "deleted_item",
                                "productId": "p1",
                                "parentId": None,
                                "position": 99,
                                "deleted": True,
                            },
                            {
                                "id": "i3",
                                "name": "Deleted Child",
                                "readableId": "deleted_child",
                                "productId": "p1",
                                "parentId": "i1",
                                "position": 0,
                                "deleted": True,
                            },
                            {
                                "id": "i2",
                                "name": "Child Item",
                                "readableId": "child_item",
                                "productId": "p1",
                                "parentId": "i1",
                                "position": 1,
                                "deleted": False,
                            },
                        ],
                    }
                }
                return _response(data)

            return _response({"data": {}})

        return httpx.Response(404, request=request)


class _DescendantPropertyTransport(httpx.BaseTransport):
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:  # type: ignore[override]
        self.requests.append(request)

        def _response(data: Dict[str, Any], status_code: int = 200) -> httpx.Response:
            return httpx.Response(status_code, json=data, request=request)

        if request.method == "POST" and request.url.path == "/v1/graphql":
            payload = json.loads(request.content.decode("utf-8"))
            query: str = payload.get("query", "")
            vars: Dict[str, Any] = payload.get("variables", {})

            if "workspaces(" in query:
                return _response({"data": {"workspaces": [
                    {"id": "w1", "orgId": "o", "name": "uh2", "projectLimit": 10},
                ]}})

            if "products(" in query:
                return _response({"data": {"products": [
                    {"id": "p1", "name": "Widget Pro", "workspaceId": "w1", "code": "WP", "description": ""},
                ]}})

            if "productVersions(" in query:
                return _response({"data": {"productVersions": [
                    {"productId": "p1", "versionNumber": 1, "title": "version 1", "description": "First version", "createdAt": "2024-01-01T00:00:00Z"},
                ]}})

            if ("sdkItems(productId:" in query and "version:" in query) or ("items(productId:" in query and "version:" in query):
                return _response({"data": {"sdkItems": [
                    {"id": "i1", "name": "Gadget A", "readableId": "gadget_a", "productId": "p1", "parentId": None, "position": 1, "deleted": False},
                    {"id": "i2", "name": "Child Item", "readableId": "child_item", "productId": "p1", "parentId": "i1", "position": 1, "deleted": False},
                ], "items": [
                    {"id": "i1", "name": "Gadget A", "readableId": "gadget_a", "productId": "p1", "parentId": None, "position": 1, "deleted": False},
                    {"id": "i2", "name": "Child Item", "readableId": "child_item", "productId": "p1", "parentId": "i1", "position": 1, "deleted": False},
                ]}})

            if "items(productId:" in query and "parentItemId" not in query and "sdkItems(" not in query:
                return _response({"data": {"items": [
                    {"id": "i1", "name": "Gadget A", "readableId": "gadget_a", "productId": "p1", "parentId": None, "position": 1},
                    {"id": "i2", "name": "Child Item", "readableId": "child_item", "productId": "p1", "parentId": "i1", "position": 1},
                ]}})

            if "properties(itemId:" in query or "sdkProperties(itemId:" in query:
                item_id = vars.get("iid")
                if item_id == "i1":
                    props = [
                        {"__typename": "TextProperty", "id": "p1", "name": "Color", "readableId": "Color", "value": "Red", "parsedValue": "Red", "deleted": False},
                    ]
                    return _response({"data": {"properties": props, "sdkProperties": props}})
                if item_id == "i2":
                    props = [
                        {"__typename": "NumericProperty", "id": "p2", "name": "Mass", "readableId": "demo_property_mass", "category": "Mass", "displayUnit": "kg", "value": "10.5", "parsedValue": 10.5, "deleted": False},
                    ]
                    return _response({"data": {"properties": props, "sdkProperties": props}})
                return _response({"data": {"properties": [], "sdkProperties": []}})

            if "parentItemId" in query:
                if vars.get("filter", {}).get("parentItemId") == "i1":
                    return _response({"data": {"items": [
                        {"id": "i2", "name": "Child Item", "readableId": "child_item", "productId": "p1", "parentId": "i1", "position": 1},
                    ]}})
                return _response({"data": {"items": []}})

            return _response({"data": {}})

        return httpx.Response(404, request=request)


def _client_with_mock_transport(t: httpx.BaseTransport, **client_kwargs: Any) -> Any:
    from poelis_sdk.client import Transport as _T

    def _init(self, base_url: str, api_key: str, timeout_seconds: float) -> None:  # type: ignore[no-redef]
        self._client = httpx.Client(base_url=base_url, transport=t, timeout=timeout_seconds)
        self._api_key = api_key
        self._timeout = timeout_seconds

    orig = _T.__init__
    _T.__init__ = _init  # type: ignore[assignment]
    try:
        from poelis_sdk import PoelisClient

        # Disable change detection by default for tests to avoid sdkProperties queries
        if "enable_change_detection" not in client_kwargs:
            client_kwargs["enable_change_detection"] = False
        client = PoelisClient(base_url="http://example.com", api_key="k", **client_kwargs)
        return client
    finally:
        _T.__init__ = orig  # type: ignore[assignment]


def test_matlab_facade_instantiation() -> None:
    pm = PoelisMatlab(api_key="test-key")
    assert pm.client is not None
    assert hasattr(pm.client, "browser")


def test_get_empty_path() -> None:
    pm = PoelisMatlab(api_key="test-key")
    with pytest.raises(ValueError, match="Path cannot be empty"):
        pm.get_value("")
    with pytest.raises(ValueError, match="Path cannot be empty"):
        pm.get_value("   ")


def test_get_invalid_path() -> None:
    pm = PoelisMatlab(api_key="test-key")
    with pytest.raises(ValueError, match="no valid components"):
        pm.get_value("   .   .   ")


def test_get_property_value() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    value = pm.get_value("uh2.Widget_Pro.gadget_a.demo_property_mass")
    
    assert isinstance(value, (int, float))
    assert value == 10.5


def test_get_property_text_value() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    value = pm.get_value("uh2.Widget_Pro.gadget_a.Color")
    
    assert isinstance(value, str)
    assert value == "Red"


def test_get_nonexistent_node() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    with pytest.raises(AttributeError, match="node 'Nonexistent' not found"):
        pm.get_value("uh2.Nonexistent.property")


def test_get_nonexistent_property() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    with pytest.raises(RuntimeError, match="Property 'nonexistent' not found"):
        pm.get_value("uh2.Widget_Pro.gadget_a.nonexistent")


def test_get_value_requires_explicit_item_path() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)

    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client

    with pytest.raises(ValueError, match="must include an item"):
        pm.get_value("uh2.Widget_Pro.demo_property_mass")


def test_get_value_requires_explicit_item_for_version_path() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)

    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client

    with pytest.raises(ValueError, match="must include an item"):
        pm.get_value("uh2.Widget_Pro.v1.demo_property_mass")


def test_get_nonexistent_property_on_explicit_item_does_not_search_descendants() -> None:
    t = _DescendantPropertyTransport()
    client = _client_with_mock_transport(t)

    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client

    with pytest.raises(RuntimeError, match="Property 'demo_property_mass' not found"):
        pm.get_value("uh2.Widget_Pro.gadget_a.demo_property_mass")

    queried_child_property = False
    for request in t.requests:
        if request.method != "POST" or request.url.path != "/v1/graphql":
            continue
        payload = json.loads(request.content.decode("utf-8"))
        query = payload.get("query", "")
        variables = payload.get("variables", {})
        if ("properties(itemId:" in query or "sdkProperties(itemId:" in query) and variables.get("iid") == "i2":
            queried_child_property = True
            break

    assert not queried_child_property


def test_list_children_root() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    children = pm.list_children()
    
    assert isinstance(children, list)
    assert "uh2" in children


def test_list_children_workspace() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    children = pm.list_children("uh2")
    
    assert isinstance(children, list)
    assert "Widget_Pro" in children


def test_list_children_version_navigation_excludes_deleted_items() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)

    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client

    version_children = pm.list_children("uh2.Widget_Pro.v1")
    assert "gadget_a" in version_children
    assert "deleted_item" not in version_children

    baseline_children = pm.list_children("uh2.Widget_Pro.gadget_a")
    assert "child_item" in baseline_children
    assert "deleted_child" not in baseline_children

    explicit_version_children = pm.list_children("uh2.Widget_Pro.v1.gadget_a")
    assert "child_item" in explicit_version_children
    assert "deleted_child" not in explicit_version_children


def test_list_children_nonexistent_path() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    with pytest.raises(AttributeError, match="node 'Nonexistent' not found"):
        pm.list_children("Nonexistent")


def test_list_properties() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    properties = pm.list_properties("uh2.Widget_Pro.gadget_a")
    
    assert isinstance(properties, list)
    assert "demo_property_mass" in properties
    assert "Color" in properties


def test_list_properties_version_navigation_excludes_deleted_properties() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t, enable_change_detection=True)

    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client

    baseline_properties = pm.list_properties("uh2.Widget_Pro.gadget_a")
    assert "demo_property_mass" in baseline_properties
    assert "Color" in baseline_properties
    assert "deleted_version_property" not in baseline_properties

    explicit_version_properties = pm.list_properties("uh2.Widget_Pro.v1.gadget_a")
    assert "demo_property_mass" in explicit_version_properties
    assert "Color" in explicit_version_properties
    assert "deleted_version_property" not in explicit_version_properties


def test_list_properties_empty_path() -> None:
    pm = PoelisMatlab(api_key="test-key")
    with pytest.raises(ValueError, match="Path cannot be empty"):
        pm.list_properties("")


def test_list_properties_nonexistent_path() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    with pytest.raises(AttributeError, match="node 'Nonexistent' not found"):
        pm.list_properties("Nonexistent.path")


def test_type_compatibility_numeric() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    value = pm.get_value("uh2.Widget_Pro.gadget_a.demo_property_mass")
    
    assert isinstance(value, (int, float))
    assert not hasattr(value, "__dict__") or not any(
        not k.startswith("_") for k in value.__dict__.keys()
    )


def test_type_compatibility_string() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    value = pm.get_value("uh2.Widget_Pro.gadget_a.Color")
    
    assert isinstance(value, str)
    assert not hasattr(value, "__dict__") or not any(
        not k.startswith("_") for k in value.__dict__.keys()
    )


def test_change_property_numeric() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    def mock_graphql(query: str, variables: Optional[Dict[str, Any]] = None) -> Any:
        if "updateNumericProperty" in query:
            return _MockResponse(200, {
                "data": {
                    "updateNumericProperty": {
                        "id": "p2",
                        "readableId": "demo_property_mass",
                        "value": "123.45",
                        "parsedValue": 123.45,
                        "type": "numeric",
                    }
                }
            })
        return t.handle_request(httpx.Request("POST", "/v1/graphql", content=json.dumps({"query": query, "variables": variables or {}}).encode()))
    
    client._transport.graphql = mock_graphql  # type: ignore[assignment]
    
    pm.change_property("uh2.Widget_Pro.draft.Gadget_A.demo_property_mass", 123.45, title="Updated mass")
    

def test_change_property_versioned_error() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    with pytest.raises((ValueError, RuntimeError, AttributeError)):
        pm.change_property("uh2.Widget_Pro.v1.Child_Item.demo_property_mass", 123.45)


class _MockResponse:
    def __init__(self, status_code: int, json_data: Dict[str, Any]) -> None:
        self.status_code = status_code
        self._json_data = json_data

    def raise_for_status(self) -> None:
        if 400 <= self.status_code < 600:
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}",
                request=httpx.Request("POST", "/v1/graphql"),
                response=httpx.Response(self.status_code),
            )

    def json(self) -> Dict[str, Any]:
        return self._json_data


def test_get_value_implicit_baseline() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    value = pm.get_value("uh2.Widget_Pro.gadget_a.demo_property_mass")
    
    assert isinstance(value, (int, float))
    assert value == 10.5


def test_get_value_explicit_baseline() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    value = pm.get_value("uh2.Widget_Pro.baseline.gadget_a.demo_property_mass")
    
    assert isinstance(value, (int, float))
    assert value == 10.5


def test_get_value_explicit_draft() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    value = pm.get_value("uh2.Widget_Pro.draft.Gadget_A.demo_property_mass")
    
    assert isinstance(value, (int, float))
    assert value == 10.5


def test_get_property_implicit_baseline() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    info = pm.get_property("uh2.Widget_Pro.gadget_a.demo_property_mass")
    
    assert isinstance(info, dict)
    assert "value" in info
    assert info["value"] == 10.5
    assert "unit" in info
    assert info["unit"] == "kg"


def test_get_property_requires_explicit_item_path() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)

    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client

    with pytest.raises(ValueError, match="must include an item"):
        pm.get_property("uh2.Widget_Pro.demo_property_mass")


def test_change_property_implicit_draft() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    queries: list[str] = []

    def mock_graphql(query: str, variables: Optional[Dict[str, Any]] = None) -> Any:
        queries.append(query)
        if "updateNumericProperty" in query:
            return _MockResponse(200, {
                "data": {
                    "updateNumericProperty": {
                        "id": "p2",
                        "readableId": "demo_property_mass",
                        "value": "123.45",
                        "parsedValue": 123.45,
                        "type": "numeric",
                    }
                }
            })
        return t.handle_request(httpx.Request("POST", "/v1/graphql", content=json.dumps({"query": query, "variables": variables or {}}).encode()))
    
    client._transport.graphql = mock_graphql  # type: ignore[assignment]
    
    pm.change_property("uh2.Widget_Pro.Gadget_A.demo_property_mass", 123.45, title="Updated mass")

    assert any("updateNumericProperty" in q for q in queries)
    # The property to update is looked up in the draft, never in a published version.
    assert not any("version:" in q or "$version" in q for q in queries)


def test_change_property_requires_explicit_item_path() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)

    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client

    with pytest.raises(ValueError, match="must include an item"):
        pm.change_property("uh2.Widget_Pro.demo_property_mass", 123.45)


def test_change_property_frozen_version_error() -> None:
    t = _MockTransport()
    client = _client_with_mock_transport(t)
    
    pm = PoelisMatlab.__new__(PoelisMatlab)
    pm.client = client
    
    with pytest.raises(ValueError, match="Cannot write to frozen version"):
        pm.change_property("uh2.Widget_Pro.v1.gadget_a.demo_property_mass", 123.45)
