from __future__ import annotations

import warnings
from typing import Any, Dict, Optional

import httpx
import pytest

from poelis_sdk.browser import _PropWrapper
from poelis_sdk.client import PoelisClient
from poelis_sdk.exceptions import InvalidInputError
from poelis_sdk.exceptions import NotFoundError, UnauthorizedError
from poelis_sdk.properties import PropertiesClient


class _MockTransport:
    def __init__(self) -> None:
        self.requests: list[Dict[str, Any]] = []
        self._response_data: Optional[Dict[str, Any]] = None

    def set_response(self, data: Dict[str, Any]) -> None:
        self._response_data = data

    def graphql(self, query: str, variables: Optional[Dict[str, Any]] = None) -> _MockResponse:
        self.requests.append({"query": query, "variables": variables or {}})
        if self._response_data is None:
            return _MockResponse(200, {"data": {"updateNumericProperty": {"id": "prop-1", "value": "123.45"}}})
        return _MockResponse(200, self._response_data)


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


@pytest.fixture
def mock_client() -> PoelisClient:
    client = PoelisClient(api_key="test-key", enable_change_detection=False)
    mock_transport = _MockTransport()
    client._transport = mock_transport  # type: ignore[assignment]
    client.properties = PropertiesClient(mock_transport)  # type: ignore[assignment]
    return client


def test_change_property_numeric_value(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "parsedValue": 10.5,
        "category": "Mass",
        "displayUnit": "kg",
        "productVersionNumber": None,  # Draft property
    }

    updated_prop = {
        "id": "prop-1",
        "readableId": "mass",
        "value": "123.45",
        "parsedValue": 123.45,
        "category": "Mass",
        "displayUnit": "kg",
        "type": "numeric",
    }
    mock_client._transport.set_response({"data": {"updateNumericProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    wrapper.change_property(123.45, title="Updated mass", description="Changed mass value")

    assert len(mock_client._transport.requests) == 1  # type: ignore[attr-defined]
    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    variables = request["variables"]

    assert variables["id"] == "prop-1"
    assert variables["value"] == "123.45"
    assert variables["reason"] == "Updated mass"
    assert variables["description"] == "Changed mass value"
    assert "updateNumericProperty" in request["query"]

    assert wrapper._raw["value"] == "123.45"
    assert wrapper._raw["parsedValue"] == 123.45


def test_change_property_numeric_array(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "values",
        "value": "[1, 2, 3]",
        "parsedValue": [1, 2, 3],
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-1",
        "readableId": "values",
        "value": "[4, 5, 6]",
        "parsedValue": [4, 5, 6],
        "type": "numeric",
    }
    mock_client._transport.set_response({"data": {"updateNumericProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    wrapper.change_property([4, 5, 6])

    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    variables = request["variables"]

    assert variables["value"] == "[4, 5, 6]"


def test_change_property_matrix_value_uses_matrix_mutation(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-m1",
        "__typename": "MatrixProperty",
        "readableId": "mass_matrix",
        "value": "[[1, 2], [3, 4]]",
        "parsedValue": [[1, 2], [3, 4]],
        "category": "Mass",
        "displayUnit": "kg",
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-m1",
        "readableId": "mass_matrix",
        "value": "[[5, 6], [7, 8]]",
        "parsedValue": [[5, 6], [7, 8]],
        "category": "Mass",
        "displayUnit": "kg",
        "type": "matrix",
    }
    mock_client._transport.set_response({"data": {"updateMatrixProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    wrapper.change_property([[5, 6], [7, 8]])

    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    variables = request["variables"]

    assert variables["id"] == "prop-m1"
    assert variables["value"] == "[[5, 6], [7, 8]]"
    assert "updateMatrixProperty" in request["query"]
    assert "updateNumericProperty" not in request["query"]


def test_change_property_text_value(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-2",
        "__typename": "TextProperty",
        "readableId": "description",
        "value": "Old text",
        "parsedValue": "Old text",
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-2",
        "readableId": "description",
        "value": "New text",
        "parsedValue": "New text",
        "type": "text",
    }
    mock_client._transport.set_response({"data": {"updateTextProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    wrapper.change_property("New text", title="Updated description")

    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    variables = request["variables"]

    assert variables["id"] == "prop-2"
    assert variables["value"] == "New text"
    assert "updateTextProperty" in request["query"]


def test_change_property_date_value(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-3",
        "__typename": "DateProperty",
        "readableId": "date",
        "value": "2024-01-01",
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-3",
        "readableId": "date",
        "value": "2025-12-31",
        "type": "date",
    }
    mock_client._transport.set_response({"data": {"updateDateProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    wrapper.change_property("2025-12-31")

    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    variables = request["variables"]

    assert variables["value"] == "2025-12-31"
    assert "updateDateProperty" in request["query"]


def test_change_property_date_invalid_format(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-3",
        "__typename": "DateProperty",
        "readableId": "date",
        "value": "2024-01-01",
        "productVersionNumber": None,
    }

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    with pytest.raises(ValueError, match="Date must be in ISO 8601 format"):
        wrapper.change_property("invalid-date")


def test_change_property_status_value(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-4",
        "__typename": "StatusProperty",
        "readableId": "status",
        "value": "DRAFT",
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-4",
        "readableId": "status",
        "value": "DONE",
        "type": "status",
    }
    mock_client._transport.set_response({"data": {"updateStatusProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    wrapper.change_property("DONE")

    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    variables = request["variables"]

    assert variables["value"] == "DONE"
    assert "updateStatusProperty" in request["query"]


def test_change_property_status_invalid_value(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-4",
        "__typename": "StatusProperty",
        "readableId": "status",
        "value": "DRAFT",
        "productVersionNumber": None,
    }

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    with pytest.raises(ValueError, match="Status must be one of"):
        wrapper.change_property("INVALID_STATUS")


def test_change_property_formula_value_is_rejected(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-f1",
        "__typename": "FormulaProperty",
        "readableId": "computed_mass",
        "value": "42",
        "formulaExpression": "@{dep-1}",
        "productVersionNumber": None,
    }

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    assert wrapper.id == "prop-f1"
    with pytest.raises(ValueError, match="update_formula_property"):
        wrapper.change_property(99)


def test_change_property_versioned_property(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "productVersionNumber": 1,
    }

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    with pytest.raises(ValueError, match="Cannot update versioned property"):
        wrapper.change_property(123.45)


def test_change_property_value_only(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "category": "Mass",
        "displayUnit": "kg",
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-1",
        "readableId": "mass",
        "value": "123.45",
        "category": "Mass",
        "displayUnit": "kg",
        "type": "numeric",
    }
    mock_client._transport.set_response({"data": {"updateNumericProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    wrapper.change_property(123.45)

    assert len(mock_client._transport.requests) == 1  # type: ignore[attr-defined]

    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    assert request["variables"]["value"] == "123.45"
    assert "category" not in request["variables"] or request["variables"].get("category") is None


def test_change_property_not_found_error(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "productVersionNumber": None,
    }

    error_response = {
        "errors": [
            {
                "message": "Property not found",
                "extensions": {"code": "not_found"},
            }
        ]
    }
    mock_client._transport.set_response(error_response)  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    with pytest.raises(NotFoundError):
        wrapper.change_property(123.45)


def test_change_property_forbidden_error(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "productVersionNumber": None,
    }

    error_response = {
        "errors": [
            {
                "message": "Permission denied",
                "extensions": {"code": "forbidden"},
            }
        ]
    }
    mock_client._transport.set_response(error_response)  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    with pytest.raises(UnauthorizedError):
        wrapper.change_property(123.45)


def test_change_property_invalid_date_error(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-3",
        "__typename": "DateProperty",
        "readableId": "date",
        "value": "2024-01-01",
        "productVersionNumber": None,
    }

    error_response = {
        "errors": [
            {
                "message": "Invalid date format",
                "extensions": {"code": "invalid_date_format"},
            }
        ]
    }
    mock_client._transport.set_response(error_response)  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    with pytest.raises(ValueError, match="Date must be in ISO 8601 format"):
        wrapper.change_property("2024-13-45")  # Invalid date that passes client validation


def test_change_property_invalid_status_error(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-4",
        "__typename": "StatusProperty",
        "readableId": "status",
        "value": "DRAFT",
        "productVersionNumber": None,
    }

    error_response = {
        "errors": [
            {
                "message": "Invalid status value",
                "extensions": {"code": "invalid_status_value"},
            }
        ]
    }
    mock_client._transport.set_response(error_response)  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)

    with pytest.raises(InvalidInputError, match="Status must be one of"):
        wrapper.change_property("DONE")  # Valid client-side but backend rejects


def test_change_property_no_client() -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "productVersionNumber": None,
    }

    wrapper = _PropWrapper(raw_prop, client=None)

    with pytest.raises(RuntimeError, match="Client not available"):
        wrapper.change_property(123.45)


def test_change_property_property_type_detection(mock_client: PoelisClient) -> None:
    raw_prop1: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-1",
        "readableId": "mass",
        "value": "123.45",
        "type": "numeric",
    }
    mock_client._transport.set_response({"data": {"updateNumericProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper1 = _PropWrapper(raw_prop1, client=mock_client)
    wrapper1.change_property(123.45)

    request = mock_client._transport.requests[0]  # type: ignore[attr-defined]
    assert "updateNumericProperty" in request["query"]

    raw_prop2: Dict[str, Any] = {
        "id": "prop-2",
        "propertyType": "text",
        "readableId": "description",
        "value": "Old text",
        "productVersionNumber": None,
    }

    updated_prop2 = {
        "id": "prop-2",
        "readableId": "description",
        "value": "New text",
        "type": "text",
    }
    mock_client._transport.set_response({"data": {"updateTextProperty": updated_prop2}})  # type: ignore[attr-defined]

    wrapper2 = _PropWrapper(raw_prop2, client=mock_client)
    wrapper2.change_property("New text")

    request2 = mock_client._transport.requests[1]  # type: ignore[attr-defined]
    assert "updateTextProperty" in request2["query"]


def test_change_property_updates_raw_data(mock_client: PoelisClient) -> None:
    raw_prop: Dict[str, Any] = {
        "id": "prop-1",
        "__typename": "NumericProperty",
        "readableId": "mass",
        "value": "10.5",
        "parsedValue": 10.5,
        "category": "Mass",
        "productVersionNumber": None,
    }

    updated_prop = {
        "id": "prop-1",
        "readableId": "mass",
        "value": "123.45",
        "parsedValue": 123.45,
        "category": "Mass",
        "displayUnit": "kg",
        "type": "numeric",
    }
    mock_client._transport.set_response({"data": {"updateNumericProperty": updated_prop}})  # type: ignore[attr-defined]

    wrapper = _PropWrapper(raw_prop, client=mock_client)
    original_raw = dict(wrapper._raw)

    wrapper.change_property(123.45)

    assert wrapper._raw["value"] == "123.45"
    assert wrapper._raw["parsedValue"] == 123.45
    assert wrapper._raw["displayUnit"] == "kg"
    assert wrapper._raw["id"] == original_raw["id"]
    assert wrapper._raw["readableId"] == original_raw["readableId"]


@pytest.mark.parametrize("arg", ["key", "readable_id"])
def test_update_property_sends_key_as_readable_id(arg: str) -> None:
    transport = _MockTransport()
    transport.set_response({"data": {"updateTextProperty": {"id": "prop-1", "readableId": "material"}}})
    client = PropertiesClient(transport)
    if arg == "readable_id":
        with pytest.warns(DeprecationWarning, match="future version"):
            client.update_text_property(id="prop-1", readable_id="material")
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            client.update_text_property(id="prop-1", key="material")
    assert transport.requests[0]["variables"]["readableId"] == "material"
