from __future__ import annotations

import random
import re
import sys
import time
from contextlib import contextmanager
from typing import Any, Dict, Iterator, Mapping, Optional

import httpx

from ._version import __version__
from .exceptions import (
    ClientError,
    HTTPError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    ServerError,
    UnauthorizedError,
)

"""HTTP transport abstraction for the Poelis SDK.

Provides a thin wrapper around httpx with sensible defaults for timeouts,
retries, and authentication headers.
"""

USER_AGENT = (
    f"poelis-sdk/{__version__} "
    f"(python/{sys.version_info.major}.{sys.version_info.minor}; httpx/{httpx.__version__})"
)

_OPERATION_NAME = re.compile(r"\s*(?:query|mutation)\s+(\w+)")


class Transport:
    """Synchronous HTTP transport using httpx.Client.

    This wrapper centralizes auth headers, timeouts, and retry behavior.
    Retries are implemented here in a simple, explicit way to avoid external
    dependencies, following the professional defaults defined in the SDK
    planning document.
    """

    user_agent: str = USER_AGENT

    def __init__(self, base_url: str, api_key: str, timeout_seconds: float) -> None:
        """Initialize the transport.

        Args:
            base_url: Base API URL.
            api_key: API key provided by backend to authenticate requests.
            timeout_seconds: Request timeout in seconds.
        """

        self._client = httpx.Client(base_url=base_url, timeout=timeout_seconds)
        self._api_key = api_key

    def _headers(self, extra: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
        headers: Dict[str, str] = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
        }
        # Always send API key as Bearer token; backend derives org/workspace from key.
        headers["Authorization"] = f"Bearer {self._api_key}"
        if extra:
            headers.update(dict(extra))
        return headers

    def get(self, path: str, params: Optional[Mapping[str, Any]] = None) -> httpx.Response:
        return self._request("GET", path, params=params)

    def post_json(self, path: str, payload: Any, *, retry: bool = True) -> httpx.Response:
        """POST a JSON body. ``retry`` is off for calls that must not be repeated."""

        return self._request("POST", path, json=payload, retry=retry)

    def put_stream(
        self,
        url: str,
        body: Any,
        headers: Mapping[str, str],
        timeout: httpx.Timeout,
    ) -> httpx.Response:
        """PUT bytes to an absolute URL. Does not send the API key or retry."""

        safe_headers = {
            key: value for key, value in headers.items() if key.lower() != "authorization"
        }
        try:
            response = self._client.request(
                "PUT", url, content=body, headers=safe_headers, timeout=timeout
            )
        except httpx.RequestError as exc:
            raise _network_error(exc) from exc
        return _raise_mapped(response)

    @contextmanager
    def get_stream(self, url: str, timeout: httpx.Timeout) -> Iterator[httpx.Response]:
        """GET an absolute URL as a stream. Does not send the API key or retry."""

        try:
            with self._client.stream("GET", url, timeout=timeout) as response:
                if not 200 <= response.status_code < 300:
                    response.read()
                yield _raise_mapped(response)
        except httpx.RequestError as exc:
            raise _network_error(exc) from exc

    def graphql(self, query: str, variables: Optional[Mapping[str, Any]] = None) -> httpx.Response:
        """Post a GraphQL operation to /v1/graphql.

        Args:
            query: GraphQL document string. Its operation name is sent as ``operationName``.
            variables: Optional mapping of variables.
        """

        payload: Dict[str, Any] = {"query": query, "variables": dict(variables or {})}
        named = _OPERATION_NAME.match(query)
        if named:
            payload["operationName"] = named.group(1)
        return self._request("POST", "/v1/graphql", json=payload)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Mapping[str, Any]] = None,
        json: Any = None,
        retry: bool = True,
    ) -> httpx.Response:
        max_attempts = 3 if retry else 1
        last_exc: Optional[Exception] = None
        for attempt in range(1, max_attempts + 1):
            try:
                response = self._client.request(
                    method, path, headers=self._headers(), params=params, json=json
                )
                if response.status_code == 429 and attempt < max_attempts:
                    retry_after = _retry_after_seconds(response)
                    time.sleep(retry_after if retry_after is not None else _backoff_sleep(attempt))
                    continue
                if (
                    500 <= response.status_code < 600
                    and method in {"GET", "HEAD"}
                    and attempt < max_attempts
                ):
                    time.sleep(_backoff_sleep(attempt))
                    continue
                return _raise_mapped(response)
            except httpx.RequestError as exc:
                last_exc = exc
                if method not in {"GET", "HEAD"} or attempt == max_attempts:
                    raise _network_error(exc) from exc
        assert last_exc is not None
        raise _network_error(last_exc) from last_exc


def _network_error(exc: Exception) -> NetworkError:
    return NetworkError(f"Could not reach the Poelis API: {exc}")


def _raise_mapped(response: httpx.Response) -> httpx.Response:
    if 200 <= response.status_code < 300:
        return response
    message = _safe_message(response)
    code = _error_code(response)
    if response.status_code == 401:
        raise UnauthorizedError(401, message=message, error_code=code)
    if response.status_code == 404:
        raise NotFoundError(404, message=message, error_code=code)
    if response.status_code == 429:
        retry_after = _retry_after_seconds(response)
        raise RateLimitError(429, message=message, retry_after_seconds=retry_after, error_code=code)
    if 400 <= response.status_code < 500:
        raise ClientError(response.status_code, message=message, error_code=code)
    if 500 <= response.status_code < 600:
        raise ServerError(response.status_code, message=message, error_code=code)
    raise HTTPError(response.status_code, message=message, error_code=code)


def _error_code(response: httpx.Response) -> Optional[str]:
    try:
        data = response.json()
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    detail = data.get("detail")
    if isinstance(detail, dict):
        data = detail
    code = data.get("error")
    return code if isinstance(code, str) else None


def _retry_after_seconds(response: httpx.Response) -> Optional[float]:
    retry_after_header = response.headers.get("Retry-After")
    if not retry_after_header:
        return None
    try:
        return float(retry_after_header)
    except Exception:
        return None


def _safe_message(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict):
            msg = data.get("message") or data.get("detail") or data.get("error")
            if isinstance(msg, str):
                return msg
        return response.text
    except Exception:
        return response.text


def _backoff_sleep(attempt: int) -> float:
    # Exponential backoff with jitter: base 0.5s, cap ~4s
    base = 0.5 * (2 ** (attempt - 1))
    return min(4.0, base + random.uniform(0, 0.25))
