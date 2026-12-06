from __future__ import annotations

import ctypes
import os
import random
import re
import ssl
import struct
import sys
import sysconfig
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Dict, Iterator, Mapping, Optional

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

_OPERATION = re.compile(r"\s*(query|mutation)\s+(\w+)")

_MAX_ATTEMPTS = 3
_MAX_RETRY_AFTER_SECONDS = 30.0
_RETRY_STATUSES = frozenset({502, 503, 504})
# Not ReadTimeout: the server may still be working.
_RETRY_ERRORS = (httpx.NetworkError, httpx.ConnectTimeout, httpx.RemoteProtocolError)

# OpenSSL 3.5.0 is the first release that implements X25519MLKEM768.
# The '?' prefix skips that group when this build does not have it.
# X25519 stays, with its own key share, until the API edge negotiates the hybrid.
_TLS_GROUPS = "?*X25519MLKEM768:*X25519:secp256r1:secp384r1"
_SSL_CTRL_SET_GROUPS_LIST = 92
_SSL_CTRL_GET_MIN_PROTO_VERSION = 130
_MISSING: Any = object()
_group_api_cache: Any = _MISSING
_openssl_libraries: list[Any] = []
_Ctrl = ctypes.CFUNCTYPE(
    ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_long, ctypes.c_char_p
)
_Clear = ctypes.CFUNCTYPE(None)


def _tls_context() -> ssl.SSLContext:
    context = httpx.create_ssl_context()
    _apply_tls_groups(context)
    return context


def _apply_tls_groups(context: ssl.SSLContext) -> None:
    set_groups = getattr(context, "set_groups", None)
    if set_groups is not None:
        try:
            set_groups(_TLS_GROUPS)
        except ssl.SSLError:
            return
        return
    apply = _openssl_group_api()
    if apply is not None:
        apply(context)


def _openssl_group_api() -> Optional[Callable[[ssl.SSLContext], None]]:
    global _group_api_cache
    if _group_api_cache is _MISSING:
        _group_api_cache = _load_openssl_group_api()
    return _group_api_cache


def _load_openssl_group_api() -> Optional[Callable[[ssl.SSLContext], None]]:
    if sys.implementation.name != "cpython" or hasattr(sys, "gettotalrefcount"):
        return None
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        return None
    try:
        ctrl, clear = _openssl_entry_points()
    except (OSError, ValueError, struct.error, AttributeError):
        return None
    if ctrl is None or clear is None:
        return None

    def apply(context: ssl.SSLContext) -> None:
        ctx = _ssl_ctx_pointer(context)
        if ctx is None:
            return
        if not _min_proto_matches(
            context, ctrl(ctx, _SSL_CTRL_GET_MIN_PROTO_VERSION, 0, None)
        ):
            return
        if ctrl(ctx, _SSL_CTRL_SET_GROUPS_LIST, 0, _TLS_GROUPS.encode()) != 1:
            clear()

    return apply


def _cfunc_address(func: Any) -> int:
    address = ctypes.cast(func, ctypes.c_void_p).value
    if not address:
        raise ValueError("missing openssl symbol")
    return address


def _min_proto_matches(context: ssl.SSLContext, actual: int) -> bool:
    reported = int(context.minimum_version)
    if reported > 0:
        return actual == reported
    # OpenSSL reports 0 when the context leaves the minimum unset.
    return actual in (0, 0x0301, 0x0302, 0x0303, 0x0304)


def _ssl_ctx_pointer(context: ssl.SSLContext) -> Optional[int]:
    # CPython PySSLContext starts with PyObject_HEAD, then SSL_CTX *ctx.
    header = ctypes.sizeof(ctypes.c_ssize_t) + ctypes.sizeof(ctypes.c_void_p)
    pointer = ctypes.cast(id(context) + header, ctypes.POINTER(ctypes.c_void_p)).contents.value
    return pointer or None


def _openssl_entry_points() -> tuple[Optional[Any], Optional[Any]]:
    libssl = _mapped_library("libssl")
    libcrypto = _mapped_library("libcrypto")
    if libssl and libcrypto:
        ssl_lib = ctypes.CDLL(libssl)
        crypto_lib = ctypes.CDLL(libcrypto)
        _openssl_libraries.extend((ssl_lib, crypto_lib))
        return (
            _Ctrl(_cfunc_address(ssl_lib.SSL_CTX_ctrl)),
            _Clear(_cfunc_address(crypto_lib.ERR_clear_error)),
        )
    ctrl_at = _executable_symbol("SSL_CTX_ctrl")
    clear_at = _executable_symbol("ERR_clear_error")
    if ctrl_at is None or clear_at is None:
        return None, None
    return _Ctrl(ctrl_at), _Clear(clear_at)


def _mapped_library(stem: str) -> Optional[str]:
    try:
        maps = open("/proc/self/maps")
    except OSError:
        return None
    with maps:
        for line in maps:
            parts = line.split()
            if len(parts) < 6:
                continue
            base = os.path.basename(parts[-1])
            if base.startswith(stem + ".so") or base.startswith(stem + "-"):
                return parts[-1]
    return None


def _executable_symbol(name: str) -> Optional[int]:
    if sys.platform != "linux":
        return None
    path = os.path.realpath(sys.executable)
    value = _elf_symbol_value(path, name)
    if value is None:
        return None
    bias = _elf_load_bias(path, value)
    if bias is None:
        return None
    return bias + value


def _elf_symbol_value(path: str, name: str) -> Optional[int]:
    header = _read_file(path, 0, 64)
    if len(header) < 64 or header[:4] != b"\x7fELF" or header[4] != 2:
        return None
    endian = "<" if header[5] == 1 else ">"
    e_shoff = struct.unpack_from(endian + "Q", header, 40)[0]
    e_shentsize = struct.unpack_from(endian + "H", header, 58)[0]
    e_shnum = struct.unpack_from(endian + "H", header, 60)[0]
    if e_shnum == 0 or e_shentsize < 64:
        return None
    sections = _read_file(path, e_shoff, e_shentsize * e_shnum)
    symtab = None
    for index in range(e_shnum):
        sh_type, sh_offset, sh_size, sh_link, sh_entsize = _section(sections, index, e_shentsize, endian)
        if sh_type == 2:
            symtab = (sh_offset, sh_size, sh_link, sh_entsize)
    if symtab is None:
        return None
    sym_offset, sym_size, str_index, sym_entsize = symtab
    if sym_entsize < 24:
        return None
    _, str_offset, str_size, _, _ = _section(sections, str_index, e_shentsize, endian)
    symbols = _read_file(path, sym_offset, sym_size)
    strings = _read_file(path, str_offset, str_size)
    wanted = name.encode()
    for index in range(sym_size // sym_entsize):
        offset = index * sym_entsize
        st_name, _, _, st_shndx, st_value, _ = struct.unpack_from(endian + "IBBHQQ", symbols, offset)
        if st_shndx == 0:
            continue
        end = strings.find(b"\x00", st_name)
        if strings[st_name:end] == wanted:
            return st_value
    return None


def _section(
    sections: bytes, index: int, entsize: int, endian: str
) -> tuple[int, int, int, int, int]:
    start = index * entsize
    sh_type = struct.unpack_from(endian + "I", sections, start + 4)[0]
    sh_offset = struct.unpack_from(endian + "Q", sections, start + 24)[0]
    sh_size = struct.unpack_from(endian + "Q", sections, start + 32)[0]
    sh_link = struct.unpack_from(endian + "I", sections, start + 40)[0]
    sh_entsize = struct.unpack_from(endian + "Q", sections, start + 56)[0]
    return sh_type, sh_offset, sh_size, sh_link, sh_entsize


def _elf_load_bias(path: str, symbol_value: int) -> Optional[int]:
    header = _read_file(path, 0, 64)
    endian = "<" if header[5] == 1 else ">"
    e_phoff = struct.unpack_from(endian + "Q", header, 32)[0]
    e_phentsize = struct.unpack_from(endian + "H", header, 54)[0]
    e_phnum = struct.unpack_from(endian + "H", header, 56)[0]
    if e_phnum == 0 or e_phentsize < 56:
        return None
    programs = _read_file(path, e_phoff, e_phentsize * e_phnum)
    for index in range(e_phnum):
        start = index * e_phentsize
        p_type, _, p_offset, p_vaddr, _, _, p_memsz, _ = struct.unpack_from(
            endian + "IIQQQQQQ", programs, start
        )
        if p_type != 1 or not (p_vaddr <= symbol_value < p_vaddr + p_memsz):
            continue
        mapped = _map_start(path, p_offset)
        if mapped is None:
            return None
        return mapped - p_vaddr
    return None


def _map_start(path: str, file_offset: int) -> Optional[int]:
    real = os.path.realpath(path)
    with open("/proc/self/maps") as handle:
        for line in handle:
            parts = line.split()
            if len(parts) < 6 or parts[-1] != real or int(parts[2], 16) != file_offset:
                continue
            return int(parts[0].split("-")[0], 16)
    return None


def _read_file(path: str, offset: int, size: int) -> bytes:
    with open(path, "rb") as handle:
        handle.seek(offset)
        data = handle.read(size)
    if len(data) != size:
        raise ValueError(path)
    return data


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

        self._client = httpx.Client(
            base_url=base_url, timeout=timeout_seconds, verify=_tls_context()
        )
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
        return self._request("GET", path, params=params, idempotent=True)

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
            query: GraphQL document string.
            variables: Optional mapping of variables.
        """

        payload: Dict[str, Any] = {"query": query, "variables": dict(variables or {})}
        operation = _OPERATION.match(query)
        if operation:
            payload["operationName"] = operation.group(2)
        is_query = operation is not None and operation.group(1) == "query"
        return self._request("POST", "/v1/graphql", json=payload, idempotent=is_query)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Mapping[str, Any]] = None,
        json: Any = None,
        retry: bool = True,
        idempotent: bool = False,
    ) -> httpx.Response:
        attempts = _MAX_ATTEMPTS if retry else 1
        attempt = 0
        while True:
            attempt += 1
            can_retry = attempt < attempts
            try:
                response = self._client.request(
                    method, path, headers=self._headers(), params=params, json=json
                )
            except httpx.RequestError as exc:
                if not (can_retry and idempotent and isinstance(exc, _RETRY_ERRORS)):
                    raise _network_error(exc) from exc
                time.sleep(_backoff_sleep(attempt))
                continue
            if can_retry and response.status_code == 429:
                retry_after = _retry_after_seconds(response)
                if retry_after is None:
                    time.sleep(_backoff_sleep(attempt))
                else:
                    time.sleep(min(retry_after, _MAX_RETRY_AFTER_SECONDS))
                continue
            if can_retry and idempotent and response.status_code in _RETRY_STATUSES:
                time.sleep(_backoff_sleep(attempt))
                continue
            return _raise_mapped(response)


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
        return max(0.0, float(retry_after_header))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(retry_after_header)
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())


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
