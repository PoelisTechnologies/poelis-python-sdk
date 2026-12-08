"""TLS group policy for the SDK HTTP client."""

from __future__ import annotations

import socket
import ssl
import struct
import threading
from typing import Any

import httpx

from poelis_sdk._transport import Transport, _tls_context

_X25519 = 0x001D
_SECP256R1 = 0x0017
_SECP384R1 = 0x0018
_CLASSICAL = frozenset({_X25519, _SECP256R1, _SECP384R1})


class _ContextWithoutSetGroups:
    """SSL context whose set_groups lookup misses, including the C-level method."""

    def __init__(self, inner: ssl.SSLContext) -> None:
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        if name == "set_groups":
            raise AttributeError(name)
        return getattr(self._inner, name)


def _client_hello_groups(context: Any) -> list[int]:
    box: dict[str, Any] = {"ready": threading.Event()}

    def serve() -> None:
        server = socket.socket()
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        box["port"] = server.getsockname()[1]
        box["ready"].set()
        conn, _ = server.accept()
        conn.settimeout(2)
        buf = b""
        try:
            while len(buf) < 5 or len(buf) < 5 + struct.unpack("!H", buf[3:5])[0]:
                chunk = conn.recv(8192)
                if not chunk:
                    break
                buf += chunk
        except socket.timeout:
            pass
        box["hello"] = buf
        conn.close()
        server.close()

    worker = threading.Thread(target=serve)
    worker.start()
    box["ready"].wait()
    sock = socket.create_connection(("127.0.0.1", box["port"]))
    try:
        context.wrap_socket(sock, server_hostname="localhost")
    except ssl.SSLError:
        pass
    else:
        sock.close()
    worker.join()
    return _supported_groups(box["hello"])


def _supported_groups(data: bytes) -> list[int]:
    record_len = struct.unpack("!H", data[3:5])[0]
    body = data[5 : 5 + record_len]
    hello_len = int.from_bytes(body[1:4], "big")
    hello = body[4 : 4 + hello_len]
    index = 34
    index += 1 + hello[index]
    suite_len = struct.unpack("!H", hello[index : index + 2])[0]
    index += 2 + suite_len
    index += 1 + hello[index]
    ext_len = struct.unpack("!H", hello[index : index + 2])[0]
    index += 2
    extensions = hello[index : index + ext_len]
    cursor = 0
    while cursor + 4 <= len(extensions):
        ext_type, ext_len = struct.unpack("!HH", extensions[cursor : cursor + 4])
        cursor += 4
        payload = extensions[cursor : cursor + ext_len]
        cursor += ext_len
        if ext_type != 10:
            continue
        list_len = struct.unpack("!H", payload[:2])[0]
        raw = payload[2 : 2 + list_len]
        return [struct.unpack("!H", raw[i : i + 2])[0] for i in range(0, len(raw), 2)]
    return []


def test_transport_installs_verifying_context(monkeypatch: Any) -> None:
    seen: dict[str, Any] = {}
    real_client = httpx.Client

    def client(*args: Any, **kwargs: Any) -> httpx.Client:
        seen["verify"] = kwargs["verify"]
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", client)
    transport = Transport("https://api.poelis.com", "k", 5)
    context = seen["verify"]
    assert isinstance(context, ssl.SSLContext)
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    assert context.minimum_version == httpx.create_ssl_context().minimum_version
    transport._client.close()


def test_set_groups_offers_hybrid_and_classical_groups(monkeypatch: Any) -> None:
    seen: list[str] = []

    def set_groups(self: ssl.SSLContext, groups: str) -> None:
        seen.append(groups)

    monkeypatch.setattr(
        ssl.SSLContext,
        "set_groups",
        set_groups,
        raising=hasattr(ssl.SSLContext, "set_groups"),
    )
    context = _tls_context()
    assert seen == ["?*X25519MLKEM768:*X25519:secp256r1:secp384r1"]
    assert context.verify_mode == ssl.CERT_REQUIRED


def test_missing_set_groups_keeps_the_default_groups(monkeypatch: Any) -> None:
    real_create = httpx.create_ssl_context
    baseline = real_create()

    def create_without_set_groups(*args: Any, **kwargs: Any) -> _ContextWithoutSetGroups:
        return _ContextWithoutSetGroups(real_create(*args, **kwargs))

    monkeypatch.setattr(httpx, "create_ssl_context", create_without_set_groups)
    context = _tls_context()
    assert getattr(context, "set_groups", None) is None
    groups = _client_hello_groups(context)
    assert groups == _client_hello_groups(baseline)
    assert set(groups) & _CLASSICAL


def test_rejected_group_list_keeps_the_default_groups(monkeypatch: Any) -> None:
    def set_groups(self: ssl.SSLContext, groups: str) -> None:
        raise ssl.SSLError("unknown group")

    monkeypatch.setattr(
        ssl.SSLContext,
        "set_groups",
        set_groups,
        raising=hasattr(ssl.SSLContext, "set_groups"),
    )
    groups = _client_hello_groups(_tls_context())
    assert groups == _client_hello_groups(httpx.create_ssl_context())
    assert set(groups) & _CLASSICAL
