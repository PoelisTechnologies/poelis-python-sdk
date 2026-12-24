"""Tests for PropertiesClient GraphQL update mutations."""

from __future__ import annotations

import json

import httpx

from tests.conftest import client_with_transport


class _Transport(httpx.BaseTransport):
    def __init__(self) -> None:
        self.queries: list[str] = []
        self.variables: list[dict] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:  # type: ignore[override]
        payload = json.loads(request.content.decode("utf-8"))
        query = payload.get("query", "")
        variables = payload.get("variables", {})
        self.queries.append(query)
        self.variables.append(variables)

        if "updateNumericProperty" in query:
            key = "updateNumericProperty"
        elif "updateMatrixProperty" in query:
            key = "updateMatrixProperty"
        elif "updateTextProperty" in query:
            key = "updateTextProperty"
        elif "updateDateProperty" in query:
            key = "updateDateProperty"
        elif "updateStatusProperty" in query:
            key = "updateStatusProperty"
        elif "createFormulaProperty" in query:
            key = "createFormulaProperty"
        elif "updateFormulaProperty" in query:
            key = "updateFormulaProperty"
        elif "sdkProperties" in query:
            rows = [{"position": 3000}, {"position": 1000}]
            return httpx.Response(200, json={"data": {"sdkProperties": rows}}, request=request)
        else:
            return httpx.Response(200, json={"data": {}}, request=request)

        return httpx.Response(
            200,
            json={"data": {key: {"id": variables.get("id"), "value": variables.get("value")}}},
            request=request,
        )


def test_update_numeric_property_sends_changed_via() -> None:
    t = _Transport()
    c = client_with_transport(t)
    result = c.properties.update_numeric_property(id="pn1", value="1.5", changed_via="PYTHON_SDK")
    assert result["id"] == "pn1"
    assert "updateNumericProperty" in t.queries[0]
    assert t.variables[0]["id"] == "pn1"
    assert t.variables[0]["value"] == "1.5"
    assert t.variables[0]["changedVia"] == "PYTHON_SDK"


def test_update_matrix_property_mutation_name() -> None:
    t = _Transport()
    c = client_with_transport(t)
    c.properties.update_matrix_property(id="pm1", value="[[1,2],[3,4]]")
    assert "updateMatrixProperty" in t.queries[0]


def test_update_text_date_status_mutations() -> None:
    t = _Transport()
    c = client_with_transport(t)
    c.properties.update_text_property(id="pt1", value="hi")
    c.properties.update_date_property(id="pd1", value="2026-07-20")
    c.properties.update_status_property(id="ps1", value="DONE")
    joined = "\n".join(t.queries)
    assert "updateTextProperty" in joined
    assert "updateDateProperty" in joined
    assert "updateStatusProperty" in joined


def test_update_status_property_requests_parsed_value() -> None:
    t = _Transport()
    c = client_with_transport(t)
    c.properties.update_status_property(id="ps1", value="DONE")
    assert len(t.queries) == 1
    assert "updateStatusProperty" in t.queries[0]
    assert "parsedValue" in t.queries[0]


def test_property_update_mutations_do_not_select_has_changes() -> None:
    t = _Transport()
    c = client_with_transport(t)
    c.properties.update_numeric_property(id="pn1", value="1.5")
    c.properties.update_numeric_property(id="pn1", value="1.5", changed_via="PYTHON_SDK")
    c.properties.update_matrix_property(id="pm1", value="[[1,2],[3,4]]")
    c.properties.update_matrix_property(id="pm1", value="[[1,2],[3,4]]", changed_via="PYTHON_SDK")
    c.properties.update_text_property(id="pt1", value="hi")
    c.properties.update_text_property(id="pt1", value="hi", changed_via="PYTHON_SDK")
    c.properties.update_date_property(id="pd1", value="2026-07-20")
    c.properties.update_date_property(id="pd1", value="2026-07-20", changed_via="PYTHON_SDK")
    c.properties.update_status_property(id="ps1", value="DONE")
    c.properties.update_status_property(id="ps1", value="DONE", changed_via="PYTHON_SDK")
    assert len(t.queries) == 10
    assert all("hasChanges" not in query for query in t.queries)


def test_create_formula_property_goes_after_the_other_properties() -> None:
    t = _Transport()
    c = client_with_transport(t)
    c.properties.create_formula_property(
        item_id="i1", name="Area", key="area", formula_expression="@{w} * @{l}"
    )
    assert t.variables[-1] == {
        "itemId": "i1",
        "name": "Area",
        "readableId": "area",
        "position": 4000,
        "formulaExpression": "@{w} * @{l}",
    }


def test_create_formula_property_keeps_a_given_position() -> None:
    t = _Transport()
    c = client_with_transport(t)
    c.properties.create_formula_property(
        item_id="i1", name="Area", key="area", formula_expression="@{w} * 2", position=0
    )
    assert [v["position"] for v in t.variables] == [0]


def test_update_formula_property_sends_only_what_changes() -> None:
    t = _Transport()
    c = client_with_transport(t)
    c.properties.update_formula_property(id="pf1", formula_expression="@{w} * 3", key="area_2")
    assert t.variables == [
        {"id": "pf1", "formulaExpression": "@{w} * 3", "readableId": "area_2"}
    ]
