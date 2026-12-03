"""Tests for exception mapping and retry/backoff behavior."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from typing import TYPE_CHECKING

import httpx
import pytest

from poelis_sdk import PoelisClient
from poelis_sdk.exceptions import (
    ClientError,
    NotFoundError,
    RateLimitError,
    ServerError,
    UnauthorizedError,
)

if TYPE_CHECKING:
    from _pytest.monkeypatch import MonkeyPatch


class _SeqTransport(httpx.BaseTransport):
    def __init__(self, responses: list[httpx.Response]) -> None:
        self._responses = responses
        self.calls = 0

    def handle_request(self, request: httpx.Request) -> httpx.Response:  # type: ignore[override]
        self.calls += 1
        return self._responses.pop(0)


def _make_client_with_transport(transport: httpx.BaseTransport) -> PoelisClient:
    from poelis_sdk.client import Transport as _T

    def _init(self, base_url: str, api_key: str, timeout_seconds: float) -> None:  # type: ignore[no-redef]
        self._client = httpx.Client(base_url=base_url, transport=transport, timeout=timeout_seconds)
        self._api_key = api_key
        self._timeout = timeout_seconds

    orig = _T.__init__
    _T.__init__ = _init  # type: ignore[assignment]
    try:
        return PoelisClient(base_url="http://example.com", api_key="k")
    finally:
        _T.__init__ = orig  # type: ignore[assignment]


def test_401_raises_unauthorized() -> None:
    t = _SeqTransport([httpx.Response(401, json={"message": "bad token"})])
    c = _make_client_with_transport(t)
    with pytest.raises(UnauthorizedError):
        c.search.products(q="x", workspace_id="ws1")


def test_400_raises_client_error() -> None:
    t = _SeqTransport([httpx.Response(400, json={"message": "bad request"})])
    c = _make_client_with_transport(t)
    with pytest.raises(ClientError) as exc_info:
        c.search.products(q="x", workspace_id="ws1")
    assert exc_info.value.status_code == 400


def test_404_raises_not_found() -> None:
    t = _SeqTransport([httpx.Response(404, json={"message": "not found"})])
    c = _make_client_with_transport(t)
    with pytest.raises(NotFoundError):
        c.search.products(q="x", workspace_id="ws1")


def test_429_retries_then_raises(monkeypatch: "MonkeyPatch") -> None:
    # two 429s then final 429 -> raise RateLimitError
    t = _SeqTransport([
        httpx.Response(429, headers={"Retry-After": "0.0"}),
        httpx.Response(429, headers={"Retry-After": "0.0"}),
        httpx.Response(429, headers={"Retry-After": "0.0"}),
    ])
    c = _make_client_with_transport(t)
    with pytest.raises(RateLimitError):
        c.search.products(q="x", workspace_id="ws1")
    assert t.calls == 3


def test_500_is_not_retried() -> None:
    t = _SeqTransport([
        httpx.Response(500, json={"message": "oops"}),
        httpx.Response(200, json={"data": {"products": []}}),
    ])
    c = _make_client_with_transport(t)
    with pytest.raises(ServerError):
        c.search.products(q="x", workspace_id="ws1")
    assert t.calls == 1


def test_query_is_retried_after_gateway_error_and_broken_connection(
    monkeypatch: "MonkeyPatch",
) -> None:
    monkeypatch.setattr("poelis_sdk._transport.time.sleep", lambda _seconds: None)
    outcomes: list[httpx.Response | Exception] = [
        httpx.Response(503),
        httpx.ConnectError("connection refused"),
        httpx.Response(200, json={"data": {"products": [{"id": "p1"}]}}),
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    c = _make_client_with_transport(httpx.MockTransport(handler))
    assert c.search.products(q="x", workspace_id="ws1")["hits"] == [{"id": "p1"}]
    assert outcomes == []


def test_mutation_is_retried_after_429_only(monkeypatch: "MonkeyPatch") -> None:
    monkeypatch.setattr("poelis_sdk._transport.time.sleep", lambda _seconds: None)
    updated = {"data": {"updateNumericProperty": {"id": "prop1"}}}
    t = _SeqTransport([httpx.Response(429), httpx.Response(200, json=updated)])
    c = _make_client_with_transport(t)
    assert c.properties.update_numeric_property(id="prop1", value="1") == {"id": "prop1"}
    assert t.calls == 2

    t = _SeqTransport([httpx.Response(502), httpx.Response(200, json=updated)])
    c = _make_client_with_transport(t)
    with pytest.raises(ServerError):
        c.properties.update_numeric_property(id="prop1", value="1")
    assert t.calls == 1


def test_retry_after_wait_is_capped_and_read_from_http_date(monkeypatch: "MonkeyPatch") -> None:
    slept: list[float] = []
    monkeypatch.setattr("poelis_sdk._transport.time.sleep", slept.append)
    in_ten_seconds = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=10), usegmt=True)
    t = _SeqTransport([
        httpx.Response(429, headers={"Retry-After": "3600"}),
        httpx.Response(429, headers={"Retry-After": in_ten_seconds}),
        httpx.Response(200, json={"data": {"products": []}}),
    ])
    c = _make_client_with_transport(t)
    c.search.products(q="x", workspace_id="ws1")
    assert slept[0] == 30.0
    assert 8.0 < slept[1] <= 10.0

