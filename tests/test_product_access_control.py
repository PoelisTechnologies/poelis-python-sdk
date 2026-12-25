from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from _pytest.monkeypatch import MonkeyPatch

from poelis_sdk import PoelisClient
from poelis_sdk.exceptions import ClientError
from poelis_sdk.models import (
    ChangedByUser,
    Product,
    UserAccessibleResources,
)


def test_product_model_with_reviewers_and_approval_mode() -> None:
    product_data = {
        "id": "prod-123",
        "name": "Test Product",
        "readableId": "test-product",
        "workspaceId": "ws-123",
        "baselineVersionNumber": 5,
        "reviewers": [
            {"id": "user-1", "userName": "Alice", "imageUrl": "https://example.com/alice.jpg"},
            {"id": "user-2", "userName": "Bob", "imageUrl": None},
        ],
        "approvalMode": "sequential",
    }
    
    product = Product(**product_data)
    
    assert product.id == "prod-123"
    assert product.name == "Test Product"
    assert len(product.reviewers) == 2
    assert product.reviewers[0].id == "user-1"
    assert product.reviewers[0].user_name == "Alice"
    assert product.reviewers[0].image_url == "https://example.com/alice.jpg"
    assert product.reviewers[1].id == "user-2"
    assert product.reviewers[1].user_name == "Bob"
    assert product.reviewers[1].image_url is None
    assert product.approval_mode == "sequential"


def test_product_model_without_reviewers_and_approval_mode() -> None:
    # Backward compatibility: minimal fields.
    product_data = {
        "id": "prod-123",
        "name": "Test Product",
    }
    
    product = Product(**product_data)
    
    assert product.id == "prod-123"
    assert product.name == "Test Product"
    assert product.reviewers == []
    assert product.approval_mode is None


def test_product_model_approval_mode_values() -> None:
    valid_modes = ["sequential", "any", "all", None]
    
    for mode in valid_modes:
        product_data = {
            "id": "prod-123",
            "name": "Test Product",
            "approvalMode": mode,
        }
        product = Product(**product_data)
        assert product.approval_mode == mode


def test_changed_by_user_model() -> None:
    user_data = {
        "id": "user-1",
        "userName": "Alice",
        "imageUrl": "https://example.com/alice.jpg",
    }
    
    user = ChangedByUser(**user_data)
    
    assert user.id == "user-1"
    assert user.user_name == "Alice"
    assert user.image_url == "https://example.com/alice.jpg"


def test_changed_by_user_without_image() -> None:
    user_data = {
        "id": "user-1",
        "userName": "Alice",
    }
    
    user = ChangedByUser(**user_data)
    
    assert user.id == "user-1"
    assert user.user_name == "Alice"
    assert user.image_url is None


def test_user_accessible_resources_model() -> None:
    resources_data = {
        "workspaces": [
            {
                "id": "ws-1",
                "name": "Workspace 1",
                "role": "EDITOR",
                "products": [
                    {
                        "id": "prod-1",
                        "name": "Product 1",
                        "role": "VIEWER",
                    },
                    {
                        "id": "prod-2",
                        "name": "Product 2",
                        "role": "EDITOR",
                    },
                ],
            },
            {
                "id": "ws-2",
                "name": "Workspace 2",
                "role": "VIEWER",
                "products": [],
            },
        ],
    }
    
    resources = UserAccessibleResources(**resources_data)
    
    assert len(resources.workspaces) == 2
    assert resources.workspaces[0].id == "ws-1"
    assert resources.workspaces[0].name == "Workspace 1"
    assert resources.workspaces[0].role == "EDITOR"
    assert len(resources.workspaces[0].products) == 2
    assert resources.workspaces[0].products[0].id == "prod-1"
    assert resources.workspaces[0].products[0].role == "VIEWER"
    assert resources.workspaces[0].products[1].role == "EDITOR"
    assert resources.workspaces[1].role == "VIEWER"
    assert len(resources.workspaces[1].products) == 0


def test_user_accessible_resources_empty() -> None:
    resources_data = {"workspaces": []}
    
    resources = UserAccessibleResources(**resources_data)
    
    assert len(resources.workspaces) == 0


def test_get_user_accessible_resources_mock(monkeypatch: "MonkeyPatch") -> None:
    mock_response_data = {
        "data": {
            "userAccessibleResources": [
                {
                    "id": "ws-1",
                    "name": "Workspace 1",
                    "role": "EDITOR",
                    "products": [
                        {
                            "id": "prod-1",
                            "name": "Product 1",
                            "role": "VIEWER",
                        },
                    ],
                },
            ],
        },
    }
    
    call_args_list: list[tuple[Any, ...]] = []
    
    class MockResponse:
        def __init__(self, json_data: dict[str, Any]) -> None:
            self._json_data = json_data
            self.status_code = 200
        
        def json(self) -> dict[str, Any]:
            return self._json_data
        
        def raise_for_status(self) -> None:
            pass
    
    def mock_graphql(query: str, variables: dict[str, Any] | None = None) -> MockResponse:
        call_args_list.append((query, variables))
        return MockResponse(mock_response_data)
    
    client = PoelisClient(api_key="test-key")
    monkeypatch.setattr(client.workspaces._t, "graphql", mock_graphql)
    
    resources = client.workspaces.get_user_accessible_resources(user_id="user-123")
    
    assert len(resources.workspaces) == 1
    assert resources.workspaces[0].id == "ws-1"
    assert resources.workspaces[0].role == "EDITOR"
    assert len(resources.workspaces[0].products) == 1
    assert resources.workspaces[0].products[0].role == "VIEWER"
    
    assert len(call_args_list) == 1
    query, variables = call_args_list[0]
    assert "userAccessibleResources" in query
    assert variables is not None
    assert variables["userId"] == "user-123"


def test_get_user_accessible_resources_error_handling(monkeypatch: "MonkeyPatch") -> None:
    mock_response_data = {
        "errors": [{"message": "User not found"}],
    }
    
    class MockResponse:
        def __init__(self, json_data: dict[str, Any]) -> None:
            self._json_data = json_data
            self.status_code = 200
        
        def json(self) -> dict[str, Any]:
            return self._json_data
        
        def raise_for_status(self) -> None:
            pass
    
    def mock_graphql(query: str, variables: dict[str, Any] | None = None) -> MockResponse:
        return MockResponse(mock_response_data)
    
    client = PoelisClient(api_key="test-key")
    monkeypatch.setattr(client.workspaces._t, "graphql", mock_graphql)
    
    with pytest.raises(ClientError, match="User not found"):
        client.workspaces.get_user_accessible_resources(user_id="user-123")


def test_get_user_accessible_resources_malformed_response(monkeypatch: "MonkeyPatch") -> None:
    mock_response_data = {
        "data": {},
    }
    
    class MockResponse:
        def __init__(self, json_data: dict[str, Any]) -> None:
            self._json_data = json_data
            self.status_code = 200
        
        def json(self) -> dict[str, Any]:
            return self._json_data
        
        def raise_for_status(self) -> None:
            pass
    
    def mock_graphql(query: str, variables: dict[str, Any] | None = None) -> MockResponse:
        return MockResponse(mock_response_data)
    
    client = PoelisClient(api_key="test-key")
    monkeypatch.setattr(client.workspaces._t, "graphql", mock_graphql)
    
    with pytest.raises(RuntimeError, match="Unexpected response from the Poelis API"):
        client.workspaces.get_user_accessible_resources(user_id="user-123")

