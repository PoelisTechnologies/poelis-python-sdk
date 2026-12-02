"""Basic tests for PoelisClient scaffolding.

These tests ensure that the client can be imported and instantiated
with minimal configuration and that resource accessors are present.
"""

from __future__ import annotations

import json
import sys
from typing import TYPE_CHECKING

import httpx

from poelis_sdk import PoelisClient, PoelisMatlab, __version__
from tests.conftest import client_with_transport

if TYPE_CHECKING:
    from _pytest.monkeypatch import MonkeyPatch


def test_client_instantiation() -> None:
    """Client instantiation validates config and exposes resources."""

    client = PoelisClient(api_key="k", base_url="http://localhost:8000")
    assert client.base_url == "http://localhost:8000/"
    assert client.org_id is None
    assert hasattr(client, "products")


def test_client_default_base_url() -> None:
    """Client uses production URL as default when base_url not provided."""

    client = PoelisClient(api_key="k")
    assert client.base_url == "https://api.poelis.com/"
    assert client.org_id is None
    assert hasattr(client, "products")


def test_client_api_key_headers(monkeypatch: "MonkeyPatch") -> None:
    """When api_key is provided, use Authorization: Bearer header by default."""

    import httpx

    from poelis_sdk.client import Transport as _T

    class _Tpt(httpx.BaseTransport):
        def __init__(self) -> None:
            self.last: httpx.Request | None = None

        def handle_request(self, request: httpx.Request) -> httpx.Response:  # type: ignore[override]
            self.last = request
            return httpx.Response(200, json={"data": [], "limit": 1, "offset": 0})

    t = _Tpt()

    def _init(self, base_url: str, api_key: str, timeout_seconds: float) -> None:  # type: ignore[no-redef]
        self._client = httpx.Client(base_url=base_url, transport=t, timeout=timeout_seconds)
        self._api_key = api_key
        self._timeout = timeout_seconds

    orig = _T.__init__
    _T.__init__ = _init  # type: ignore[assignment]
    try:
        client = PoelisClient(api_key="poelis_live_abc", base_url="http://localhost:8000")
        # trigger a request to test headers
        client._transport.get("/health")
        assert t.last is not None
        assert t.last.headers.get("Authorization") == "Bearer poelis_live_abc"
        assert "X-API-Key" not in t.last.headers
        assert "X-Poelis-Api-Key" not in t.last.headers
    finally:
        _T.__init__ = orig  # type: ignore[assignment]


def test_from_env(monkeypatch: "MonkeyPatch") -> None:
    """from_env reads env vars and constructs client accordingly."""

    monkeypatch.setenv("POELIS_BASE_URL", "http://localhost:8000")
    monkeypatch.setenv("POELIS_API_KEY", "poelis_live_abc")

    c = PoelisClient.from_env()
    assert c.base_url == "http://localhost:8000/"


def test_from_env_default_url(monkeypatch: "MonkeyPatch") -> None:
    """from_env uses production URL as default when POELIS_BASE_URL not set."""

    monkeypatch.delenv("POELIS_BASE_URL", raising=False)
    monkeypatch.setenv("POELIS_API_KEY", "poelis_live_abc")

    c = PoelisClient.from_env()
    assert c.base_url == "https://api.poelis.com/"


def test_graphql_request_names_the_sdk_and_the_operation() -> None:
    """The backend reads the client from User-Agent and the operation from operationName."""

    sent: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(200, json={"data": {"workspaces": []}})

    client = client_with_transport(httpx.MockTransport(handler))
    client.workspaces.list(limit=1, offset=0)

    python = f"{sys.version_info.major}.{sys.version_info.minor}"
    assert sent[0].headers["User-Agent"] == (
        f"poelis-sdk/{__version__} (python/{python}; httpx/{httpx.__version__})"
    )
    assert json.loads(sent[0].content)["operationName"] == "SdkListWorkspaces"

    matlab = PoelisMatlab(api_key="k", base_url="http://example.com")
    matlab.client._transport._client = client._transport._client
    matlab.client.workspaces.list(limit=1, offset=0)
    assert sent[1].headers["User-Agent"].endswith(") matlab")
