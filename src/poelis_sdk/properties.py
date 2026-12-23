from __future__ import annotations

import json
import warnings
from typing import Any, Dict, Optional

from ._transport import Transport
from ._api_errors import raise_for_errors

"""Properties resource client for updating property values."""

_READABLE_ID_DEPRECATED = (
    "readable_id is deprecated and will be removed in a future version. Use key instead."
)

_FORMULA_FIELDS = (
    "id readableId itemId name position value parsedValue formulaExpression draftPropertyId deleted"
)

_CREATE_FORMULA_MUTATION = f"""
mutation SdkCreateFormulaProperty(
  $itemId: ID!, $name: String!, $readableId: String!, $position: Float!, $formulaExpression: String!
) {{
  createFormulaProperty(
    itemId: $itemId
    name: $name
    readableId: $readableId
    position: $position
    formulaExpression: $formulaExpression
  ) {{ {_FORMULA_FIELDS} }}
}}
"""

_UPDATE_FORMULA_MUTATION = f"""
mutation SdkUpdateFormulaProperty(
  $id: ID!, $itemId: ID, $name: String, $readableId: String, $position: Float,
  $formulaExpression: String, $reason: String, $description: String, $changedVia: ChangedVia
) {{
  updateFormulaProperty(
    id: $id
    itemId: $itemId
    name: $name
    readableId: $readableId
    position: $position
    formulaExpression: $formulaExpression
    reason: $reason
    description: $description
    changedVia: $changedVia
  ) {{ {_FORMULA_FIELDS} }}
}}
"""

_PROPERTY_POSITIONS_QUERY = """
query SdkPropertyPositions($itemId: ID!) {
  sdkProperties(itemId: $itemId) {
    ... on SdkNumericProperty { position }
    ... on SdkFormulaProperty { position }
    ... on SdkMatrixProperty { position }
    ... on SdkTextProperty { position }
    ... on SdkDateProperty { position }
    ... on SdkStatusProperty { position }
  }
}
"""


def _resolved_key(key: Optional[str], readable_id: Optional[str]) -> Optional[str]:
    """Return the key to send. `readable_id` still works and warns."""
    if readable_id is not None:
        warnings.warn(_READABLE_ID_DEPRECATED, DeprecationWarning, stacklevel=3)
    if key is not None:
        return key
    return readable_id


class PropertiesClient:
    """Client for updating property values."""

    def __init__(self, transport: Transport) -> None:
        """Initialize with shared transport.

        Args:
            transport: Shared transport used by the SDK.
        """
        self._t = transport

    def update_numeric_property(
        self,
        *,
        id: str,  # noqa: A002
        value: Optional[str] = None,
        item_id: Optional[str] = None,
        name: Optional[str] = None,
        key: Optional[str] = None,
        readable_id: Optional[str] = None,
        position: Optional[float] = None,
        category: Optional[str] = None,
        display_unit: Optional[str] = None,
        reason: Optional[str] = None,
        description: Optional[str] = None,
        changed_via: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a numeric property.

        Args:
            id: Property ID (required).
            value: New value as JSON string (scalar, 1D array, or 2D matrix).
            item_id: Optional item ID to move property to.
            name: Optional property name.
            key: Optional new key.
            readable_id: Deprecated. Use `key`. This will be removed in a future version.
            position: Optional position for ordering.
            category: Optional category (auto-normalized to uppercase snake_case).
            display_unit: Optional display unit.
            reason: Change title. Required with description when the product requires both.
            description: Change description. Required with reason when the product requires both.

        Returns:
            Dict[str, Any]: Updated property object from backend.

        Raises:
            NotFoundError: If property doesn't exist.
            UnauthorizedError: If permission denied.
            InvalidInputError: If the API rejects the value.
            ClientError: For other rejected requests.
        """
        # Build mutation - include changedVia only if provided
        if changed_via is not None:
            mutation = (
                "mutation SdkUpdateNumericProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $category: String, $displayUnit: String, "
                "$reason: String, $description: String, $changedVia: ChangedVia) {\n"
                "  updateNumericProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    category: $category\n"
                "    displayUnit: $displayUnit\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "    changedVia: $changedVia\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "    parsedValue\n"
                "    category\n"
                "    displayUnit\n"
                "  }\n"
                "}"
            )
        else:
            mutation = (
                "mutation SdkUpdateNumericProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $category: String, $displayUnit: String, "
                "$reason: String, $description: String) {\n"
                "  updateNumericProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    category: $category\n"
                "    displayUnit: $displayUnit\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "    parsedValue\n"
                "    category\n"
                "    displayUnit\n"
                "  }\n"
                "}"
            )

        variables: Dict[str, Any] = {"id": id}
        if item_id is not None:
            variables["itemId"] = item_id
        if name is not None:
            variables["name"] = name
        resolved_key = _resolved_key(key, readable_id)
        if resolved_key is not None:
            variables["readableId"] = resolved_key
        if position is not None:
            variables["position"] = position
        if value is not None:
            variables["value"] = value
        if category is not None:
            variables["category"] = category
        if display_unit is not None:
            variables["displayUnit"] = display_unit
        if reason is not None:
            variables["reason"] = reason
        if description is not None:
            variables["description"] = description
        if changed_via is not None:
            variables["changedVia"] = changed_via

        resp = self._t.graphql(query=mutation, variables=variables)
        resp.raise_for_status()
        payload = resp.json()

        # CRITICAL: Check for errors FIRST - backend must enforce permissions
        # If a VIEWER user can write, the backend is not properly enforcing permissions
        raise_for_errors(payload, write=True)

        property_data = payload.get("data", {}).get("updateNumericProperty")
        if property_data is None:
            raise RuntimeError("Unexpected response from the Poelis API: missing 'updateNumericProperty'")

        return property_data

    def update_text_property(
        self,
        *,
        id: str,  # noqa: A002
        value: Optional[str] = None,
        item_id: Optional[str] = None,
        name: Optional[str] = None,
        key: Optional[str] = None,
        readable_id: Optional[str] = None,
        position: Optional[float] = None,
        reason: Optional[str] = None,
        description: Optional[str] = None,
        changed_via: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a text property.

        Args:
            id: Property ID (required).
            value: New text value.
            item_id: Optional item ID to move property to.
            name: Optional property name.
            key: Optional new key.
            readable_id: Deprecated. Use `key`. This will be removed in a future version.
            position: Optional position for ordering.
            reason: Change title. Required with description when the product requires both.
            description: Change description. Required with reason when the product requires both.

        Returns:
            Dict[str, Any]: Updated property object from backend.

        Raises:
            NotFoundError: If property doesn't exist.
            UnauthorizedError: If permission denied.
            InvalidInputError: If the API rejects the value.
            ClientError: For other rejected requests.
        """
        # Build mutation - include changedVia only if provided
        if changed_via is not None:
            mutation = (
                "mutation SdkUpdateTextProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $reason: String, $description: String, $changedVia: ChangedVia) {\n"
                "  updateTextProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "    changedVia: $changedVia\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "    parsedValue\n"
                "  }\n"
                "}"
            )
        else:
            mutation = (
                "mutation SdkUpdateTextProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $reason: String, $description: String) {\n"
                "  updateTextProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "    parsedValue\n"
                "  }\n"
                "}"
            )

        variables: Dict[str, Any] = {"id": id}
        if item_id is not None:
            variables["itemId"] = item_id
        if name is not None:
            variables["name"] = name
        resolved_key = _resolved_key(key, readable_id)
        if resolved_key is not None:
            variables["readableId"] = resolved_key
        if position is not None:
            variables["position"] = position
        if value is not None:
            variables["value"] = value
        if reason is not None:
            variables["reason"] = reason
        if description is not None:
            variables["description"] = description
        if changed_via is not None:
            variables["changedVia"] = changed_via

        resp = self._t.graphql(query=mutation, variables=variables)
        resp.raise_for_status()
        payload = resp.json()

        # CRITICAL: Check for errors FIRST - backend must enforce permissions
        # If a VIEWER user can write, the backend is not properly enforcing permissions
        raise_for_errors(payload, write=True)

        property_data = payload.get("data", {}).get("updateTextProperty")
        if property_data is None:
            raise RuntimeError("Unexpected response from the Poelis API: missing 'updateTextProperty'")

        return property_data

    def update_matrix_property(
        self,
        *,
        id: str,  # noqa: A002
        value: Optional[str] = None,
        item_id: Optional[str] = None,
        name: Optional[str] = None,
        key: Optional[str] = None,
        readable_id: Optional[str] = None,
        position: Optional[float] = None,
        category: Optional[str] = None,
        display_unit: Optional[str] = None,
        reason: Optional[str] = None,
        description: Optional[str] = None,
        changed_via: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a matrix property.

        Args:
            id: Property ID (required).
            value: New matrix value as a JSON string.
            item_id: Optional item ID to move property to.
            name: Optional property name.
            key: Optional new key.
            readable_id: Deprecated. Use `key`. This will be removed in a future version.
            position: Optional position for ordering.
            category: Optional category (auto-normalized by the backend).
            display_unit: Optional display unit.
            reason: Change title. Required with description when the product requires both.
            description: Change description. Required with reason when the product requires both.
            changed_via: Optional source of the change.

        Returns:
            Dict[str, Any]: Updated property object from backend.
        """
        if changed_via is not None:
            mutation = (
                "mutation SdkUpdateMatrixProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $category: String, $displayUnit: String, "
                "$reason: String, $description: String, $changedVia: ChangedVia) {\n"
                "  updateMatrixProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    category: $category\n"
                "    displayUnit: $displayUnit\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "    changedVia: $changedVia\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "    parsedValue\n"
                "    category\n"
                "    displayUnit\n"
                "  }\n"
                "}"
            )
        else:
            mutation = (
                "mutation SdkUpdateMatrixProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $category: String, $displayUnit: String, "
                "$reason: String, $description: String) {\n"
                "  updateMatrixProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    category: $category\n"
                "    displayUnit: $displayUnit\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "    parsedValue\n"
                "    category\n"
                "    displayUnit\n"
                "  }\n"
                "}"
            )

        variables: Dict[str, Any] = {"id": id}
        if item_id is not None:
            variables["itemId"] = item_id
        if name is not None:
            variables["name"] = name
        resolved_key = _resolved_key(key, readable_id)
        if resolved_key is not None:
            variables["readableId"] = resolved_key
        if position is not None:
            variables["position"] = position
        if value is not None:
            variables["value"] = value
        if category is not None:
            variables["category"] = category
        if display_unit is not None:
            variables["displayUnit"] = display_unit
        if reason is not None:
            variables["reason"] = reason
        if description is not None:
            variables["description"] = description
        if changed_via is not None:
            variables["changedVia"] = changed_via

        resp = self._t.graphql(query=mutation, variables=variables)
        resp.raise_for_status()
        payload = resp.json()

        raise_for_errors(payload, write=True)

        property_data = payload.get("data", {}).get("updateMatrixProperty")
        if property_data is None:
            raise RuntimeError("Unexpected response from the Poelis API: missing 'updateMatrixProperty'")

        return property_data

    def update_date_property(
        self,
        *,
        id: str,  # noqa: A002
        value: Optional[str] = None,
        item_id: Optional[str] = None,
        name: Optional[str] = None,
        key: Optional[str] = None,
        readable_id: Optional[str] = None,
        position: Optional[float] = None,
        reason: Optional[str] = None,
        description: Optional[str] = None,
        changed_via: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a date property.

        Args:
            id: Property ID (required).
            value: New date value in ISO 8601 format (YYYY-MM-DD).
            item_id: Optional item ID to move property to.
            name: Optional property name.
            key: Optional new key.
            readable_id: Deprecated. Use `key`. This will be removed in a future version.
            position: Optional position for ordering.
            reason: Change title. Required with description when the product requires both.
            description: Change description. Required with reason when the product requires both.

        Returns:
            Dict[str, Any]: Updated property object from backend.

        Raises:
            NotFoundError: If property doesn't exist.
            UnauthorizedError: If permission denied.
            ValueError: If date format is invalid.
            InvalidInputError: If the API rejects the value.
            ClientError: For other rejected requests.
        """
        # Build mutation - include changedVia only if provided
        if changed_via is not None:
            mutation = (
                "mutation SdkUpdateDateProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $reason: String, $description: String, $changedVia: ChangedVia) {\n"
                "  updateDateProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "    changedVia: $changedVia\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "  }\n"
                "}"
            )
        else:
            mutation = (
                "mutation SdkUpdateDateProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: String, $reason: String, $description: String) {\n"
                "  updateDateProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "  }\n"
                "}"
            )

        variables: Dict[str, Any] = {"id": id}
        if item_id is not None:
            variables["itemId"] = item_id
        if name is not None:
            variables["name"] = name
        resolved_key = _resolved_key(key, readable_id)
        if resolved_key is not None:
            variables["readableId"] = resolved_key
        if position is not None:
            variables["position"] = position
        if value is not None:
            variables["value"] = value
        if reason is not None:
            variables["reason"] = reason
        if description is not None:
            variables["description"] = description
        if changed_via is not None:
            variables["changedVia"] = changed_via

        resp = self._t.graphql(query=mutation, variables=variables)
        resp.raise_for_status()
        payload = resp.json()

        # CRITICAL: Check for errors FIRST - backend must enforce permissions
        # If a VIEWER user can write, the backend is not properly enforcing permissions
        raise_for_errors(payload, write=True)

        property_data = payload.get("data", {}).get("updateDateProperty")
        if property_data is None:
            raise RuntimeError("Unexpected response from the Poelis API: missing 'updateDateProperty'")

        return property_data

    def update_status_property(
        self,
        *,
        id: str,  # noqa: A002
        value: Optional[str] = None,
        item_id: Optional[str] = None,
        name: Optional[str] = None,
        key: Optional[str] = None,
        readable_id: Optional[str] = None,
        position: Optional[float] = None,
        reason: Optional[str] = None,
        description: Optional[str] = None,
        changed_via: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a status property.

        Args:
            id: Property ID (required).
            value: New status value (DRAFT, UNDER_REVIEW, or DONE).
            item_id: Optional item ID to move property to.
            name: Optional property name.
            key: Optional new key.
            readable_id: Deprecated. Use `key`. This will be removed in a future version.
            position: Optional position for ordering.
            reason: Change title. Required with description when the product requires both.
            description: Change description. Required with reason when the product requires both.

        Returns:
            Dict[str, Any]: Updated property object from backend.

        Raises:
            NotFoundError: If property doesn't exist.
            UnauthorizedError: If permission denied.
            ValueError: If status value is invalid.
            InvalidInputError: If the API rejects the value.
            ClientError: For other rejected requests.
        """
        # Build mutation - include changedVia only if provided
        if changed_via is not None:
            mutation = (
                "mutation SdkUpdateStatusProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: StatusPropertyValue, $reason: String, $description: String, $changedVia: ChangedVia) {\n"
                "  updateStatusProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "    changedVia: $changedVia\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    parsedValue\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "  }\n"
                "}"
            )
        else:
            mutation = (
                "mutation SdkUpdateStatusProperty($id: ID!, $itemId: ID, $name: String, $readableId: String, "
                "$position: Float, $value: StatusPropertyValue, $reason: String, $description: String) {\n"
                "  updateStatusProperty(\n"
                "    id: $id\n"
                "    itemId: $itemId\n"
                "    name: $name\n"
                "    readableId: $readableId\n"
                "    position: $position\n"
                "    value: $value\n"
                "    reason: $reason\n"
                "    description: $description\n"
                "  ) {\n"
                "    id\n"
                "    readableId\n"
                "    itemId\n"
                "    name\n"
                "    position\n"
                "    value\n"
                "    parsedValue\n"
                "    draftPropertyId\n"
                "    deleted\n"
                "  }\n"
                "}"
            )

        variables: Dict[str, Any] = {"id": id}
        if item_id is not None:
            variables["itemId"] = item_id
        if name is not None:
            variables["name"] = name
        resolved_key = _resolved_key(key, readable_id)
        if resolved_key is not None:
            variables["readableId"] = resolved_key
        if position is not None:
            variables["position"] = position
        if value is not None:
            variables["value"] = value
        if reason is not None:
            variables["reason"] = reason
        if description is not None:
            variables["description"] = description
        if changed_via is not None:
            variables["changedVia"] = changed_via

        resp = self._t.graphql(query=mutation, variables=variables)
        resp.raise_for_status()
        payload = resp.json()

        # CRITICAL: Check for errors FIRST - backend must enforce permissions
        # If a VIEWER user can write, the backend is not properly enforcing permissions
        raise_for_errors(payload, write=True)

        property_data = payload.get("data", {}).get("updateStatusProperty")
        if property_data is None:
            raise RuntimeError("Unexpected response from the Poelis API: missing 'updateStatusProperty'")

        return property_data

    def create_formula_property(
        self,
        *,
        item_id: str,
        name: str,
        key: str,
        formula_expression: str,
        position: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Create a formula property on a draft item. Poelis computes its value.

        Args:
            item_id: Draft item to create the property on.
            name: Property name.
            key: Property key, unique on the item.
            formula_expression: Expression that refers to other properties by id as
                ``@{property_id}``, for example ``"@{id1} * @{id2}"``. Each one must be a
                numeric or formula property in the draft of the same workspace that you
                can access. The expression needs at least one.
            position: Optional position for ordering. Defaults to after the item's
                other properties.

        Returns:
            Dict[str, Any]: Created property object from backend, with the computed value.

        Raises:
            NotFoundError: If the item doesn't exist.
            UnauthorizedError: If permission denied.
            InvalidInputError: If the expression or one of its references is not valid.
            ClientError: For other rejected requests, such as a key that is already used.
        """
        if position is None:
            position = self._next_position(item_id)
        return self._write_formula(
            _CREATE_FORMULA_MUTATION,
            "createFormulaProperty",
            {
                "itemId": item_id,
                "name": name,
                "readableId": key,
                "position": position,
                "formulaExpression": formula_expression,
            },
        )

    def update_formula_property(
        self,
        *,
        id: str,  # noqa: A002
        formula_expression: Optional[str] = None,
        item_id: Optional[str] = None,
        name: Optional[str] = None,
        key: Optional[str] = None,
        position: Optional[float] = None,
        reason: Optional[str] = None,
        description: Optional[str] = None,
        changed_via: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a formula property. Poelis computes the value of a new expression.

        Args:
            id: Property ID (required).
            formula_expression: New expression, with the same rules as in
                `create_formula_property`. If it is rejected, the formula does not change.
            item_id: Optional item ID to move property to.
            name: Optional property name.
            key: Optional new key.
            position: Optional position for ordering.
            reason: Change title. Required with description when the product requires both.
            description: Change description. Required with reason when the product requires both.

        Returns:
            Dict[str, Any]: Updated property object from backend, with the computed value.

        Raises:
            NotFoundError: If property doesn't exist.
            UnauthorizedError: If permission denied.
            InvalidInputError: If the expression or one of its references is not valid.
            ClientError: For other rejected requests, such as a missing change title.
        """
        variables = {
            "id": id,
            "itemId": item_id,
            "name": name,
            "readableId": key,
            "position": position,
            "formulaExpression": formula_expression,
            "reason": reason,
            "description": description,
            "changedVia": changed_via,
        }
        return self._write_formula(
            _UPDATE_FORMULA_MUTATION,
            "updateFormulaProperty",
            {field: value for field, value in variables.items() if value is not None},
        )

    def _write_formula(
        self, mutation: str, field: str, variables: Dict[str, Any]
    ) -> Dict[str, Any]:
        resp = self._t.graphql(query=mutation, variables=variables)
        resp.raise_for_status()
        payload = resp.json()
        raise_for_errors(payload, write=True)
        property_data = (payload.get("data") or {}).get(field)
        if property_data is None:
            raise RuntimeError(f"Unexpected response from the Poelis API: missing '{field}'")
        return property_data

    def _next_position(self, item_id: str) -> float:
        """Return a position after the item's draft properties, spaced like the REST API."""
        resp = self._t.graphql(query=_PROPERTY_POSITIONS_QUERY, variables={"itemId": item_id})
        resp.raise_for_status()
        payload = resp.json()
        raise_for_errors(payload)
        rows = (payload.get("data") or {}).get("sdkProperties") or []
        return max((row["position"] for row in rows), default=0) + 1000

    @staticmethod
    def _convert_numeric_value(value: Any) -> str:
        """Convert a numeric value to JSON string format for GraphQL.

        NumericProperty: scalar or 1D array. MatrixProperty: 2D array.
        """
        if isinstance(value, (list, tuple)):
            if len(value) == 0:
                value = []
            elif isinstance(value[0], (list, tuple)):
                value = [list(row) if isinstance(row, tuple) else row for row in value]
            else:
                value = list(value)
        return json.dumps(value)

    @staticmethod
    def _validate_date_format(value: str) -> str:
        """Validate and return date string in ISO 8601 format.

        Args:
            value: Date string to validate.

        Returns:
            str: Validated date string.

        Raises:
            ValueError: If date format is invalid.
        """
        if not isinstance(value, str):
            raise ValueError("Date value must be a string in ISO 8601 format: YYYY-MM-DD")

        # Basic validation: YYYY-MM-DD format
        parts = value.split("-")
        if len(parts) != 3:
            raise ValueError("Date must be in ISO 8601 format: YYYY-MM-DD")

        try:
            _, month, day = int(parts[0]), int(parts[1]), int(parts[2])
            # Basic range checks
            if not (1 <= month <= 12) or not (1 <= day <= 31):
                raise ValueError("Date must be in ISO 8601 format: YYYY-MM-DD")
            # More thorough validation would require datetime, but backend will validate
            return value
        except ValueError as e:
            raise ValueError("Date must be in ISO 8601 format: YYYY-MM-DD") from e

    @staticmethod
    def _validate_status_value(value: str) -> str:
        """Validate status enum value.

        Args:
            value: Status value to validate.

        Returns:
            str: Validated status value.

        Raises:
            ValueError: If status value is invalid.
        """
        valid_statuses = {"DRAFT", "UNDER_REVIEW", "DONE"}
        if value not in valid_statuses:
            raise ValueError(f"Status must be one of: DRAFT, UNDER_REVIEW, DONE. Got: {value}")
        return value
