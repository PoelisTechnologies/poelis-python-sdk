# Poelis Python SDK

Python SDK for Poelis - explore your data with simple dot notation.

## IDE Compatibility & Autocomplete

The Poelis SDK works in all Python environments, but autocomplete behavior varies by IDE:

### ✅ VS Code (Recommended for Notebooks)
- **Autocomplete**: Works perfectly with dynamic attributes
- **Setup**: No configuration needed
- **Experience**: Full autocomplete at all levels

### ⚠️ PyCharm (Jupyter Notebooks)
- **Autocomplete**: Limited - PyCharm uses static analysis and doesn't see dynamic attributes
- **Code execution**: Works perfectly (attributes are real and functional)
- **Workaround**: Call the relevant `list_*().names` at each level to prime autocomplete

## Examples

See `notebooks/try_poelis_sdk.ipynb` for complete examples including authentication, data exploration, and search queries.

## Installation

- Python >= 3.11
- API base URL reachable from your environment

```bash
pip install -U poelis-sdk
```

## TLS

On Python 3.15 and later, HTTPS requests offer the hybrid group `X25519MLKEM768` (OpenSSL 3.5.0 or later) plus `X25519`, `secp256r1`, and `secp384r1`. Older Pythons keep the interpreter's default groups.

## Quick Start

The SDK and the MATLAB toolbox use an **SDK key**. A REST API key does not work here: it is only for the public REST API.

1. In Poelis, go to **Settings → SDK Keys**
2. Click **Create SDK Key**
3. Copy the key (shown only once) and store it securely, for example as an environment variable:

```python
from poelis_sdk import PoelisClient

# Create client
poelis_client = PoelisClient(
    api_key="poelis_sdk_A1B2C3...",    # SDK key from Settings → SDK Keys
)
```

## List items

`items.list` returns one page of a product's items, in the draft or at a version: pass a version number, `"baseline"`, or `None` for the draft. `items.iter_all` walks every page.

`parent_item_id` is the parent's id in that same draft or version. `parent_draft_item_id` is the parent's draft id.

```python
items = poelis_client.items.list("product-id", version="baseline", limit=50)
for item in poelis_client.items.iter_all("product-id", version=3, root_only=True):
    print(item.id, item.key, item.name, item.parent_item_id)
```

## Upload a file

`files.upload` asks for a signed URL, sends the file bytes to storage, then completes the upload. It uses the API key already set on the client. A file over 5 GiB, or an empty file, is refused before any request.

Pass an item id, or a property id together with its type.

```python
uploaded = poelis_client.files.upload("specs/drawing.pdf", item_id="item-id")
uploaded.file_id

uploaded = poelis_client.files.upload(
    "notes.docx",
    property_id="property-id",
    property_type="text",
)
```

A second file with the same size and content type in the workspace returns HTTP 409. Pass `allow_duplicate=True` to store it anyway.

## List files

`files.list` returns the files linked to one item or one property. Pass `version` to see the files as they were at a product version: a version number, `"baseline"`, or `None` for the draft.

```python
files = poelis_client.files.list(property_id="property-id")
files = poelis_client.files.list(item_id="item-id", version="baseline")
files = poelis_client.files.list(item_id="item-id", version=3, include_property_files=True)

for f in files:
    print(f.id, f.name, f.size_bytes, f.uploaded_at)
```

## Download a file

`files.download` writes a file's bytes to a path and returns that path. The bytes come from a short-lived signed storage URL; the API key is not sent to storage. The file appears at `dest` only once it is complete.

```python
from pathlib import Path

out = Path("downloads")
out.mkdir(exist_ok=True)
for f in poelis_client.files.list(item_id="item-id"):
    poelis_client.files.download(f.id, out / f.name)

# The file as it was in a product version, or in the baseline
poelis_client.files.download("file-id", "spec_v3.pdf", product_id="product-id", version=3)
poelis_client.files.download("file-id", "spec.pdf", product_id="product-id", version="baseline")
```

Documents written inside Poelis have no stored file yet, so they raise `FileNotDownloadableError`.

## Browser Usage

The browser lets you navigate your Poelis data with simple dot notation:

```python
# Navigate through your data
poelis = poelis_client.browser

# List workspaces
poelis.list_workspaces().names  # ['workspace1', 'workspace2', ...]

# Access workspace
ws = poelis.workspace1

# List products in workspace  
ws.list_products().names  # ['product1', 'product2', ...]

# Access product
product = ws.product1

# List items in product
product.list_items().names  # ['item1', 'item2', ...]

# Access item and its properties
item = product.item1

# List children by type for more control
item.list_items().names       # ['child_item1', 'child_item2'] - only child items
item.list_properties().names  # ['Color', 'Weight', ...] - only properties

# Access property values directly
item_value = item.some_property.value  # Access property values directly
item_category = item.some_property.category  # Access property categories directly
item_unit = item.some_property.unit  # Access property units directly
```

### Formula properties

For property type `formula`, `property.category` and `property.unit` is always `None`. The unit is part of the value itself: the value is the computed result of the expression (e.g. `"10 kg"`), so there is no separate unit field. For invalid formulas, `property.value` is `None`.

A formula refers to other properties by id, as `@{property-id}`. Read the ids from the draft, because a property in a version has another id. Poelis computes the value:

```python
item = product.draft.item1

area = poelis_client.properties.create_formula_property(
    item_id="item-id",
    name="Area",
    key="area",
    formula_expression=f"@{{{item.width.id}}} * @{{{item.length.id}}}",
)
print(area["value"])  # e.g. "6 m^2"

poelis_client.properties.update_formula_property(
    id=area["id"],
    formula_expression=f"@{{{item.width.id}}} * 2",
)
```

`items.list` returns the item ids. You can use numeric and formula properties of any product in the same workspace that you have access to. If an expression is not valid, the SDK raises `InvalidInputError` and nothing is saved.

## Property Change Detection

The SDK can automatically warn you when property values change between script/notebook runs. This is useful when you're using property values for calculations and want to be notified if a colleague changes them in the webapp.

Change detection is on by default. It writes two files in the working directory:

- `.poelis/baseline.json`: the values seen on the first access, written as soon as a property is read
- `poelis_changes.log`: the changes found, appended when a value differs from its baseline

If you rely on the default, the SDK emits one `FutureWarning` when it first writes the baseline file, because the default will become `False` in a future version. Choose a setting explicitly to keep the current behaviour or to stop writing files:

```python
client = PoelisClient(api_key="...", enable_change_detection=False)
# or, with the environment variables:
client = PoelisClient.from_env(enable_change_detection=False)
```

Use `baseline_file` and `log_file` to write the files somewhere else.


## License

MIT
