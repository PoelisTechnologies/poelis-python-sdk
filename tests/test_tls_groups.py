"""TLS group policy for the SDK HTTP client."""

from __future__ import annotations

import socket
import ssl
import struct
import threading
from typing import Any

import httpx

from poelis_sdk._transport import (
    _TLS_GROUPS,
    Transport,
    _openssl_group_api,
    _tls_context,
)

_X25519MLKEM768 = 0x11EC
_X25519 = 0x001D
_SECP256R1 = 0x0017
_SECP384R1 = 0x0018
_CLASSICAL = frozenset({_X25519, _SECP256R1, _SECP384R1})


def _client_hello(context: ssl.SSLContext) -> tuple[list[int], list[int]]:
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

    threading.Thread(target=serve, daemon=True).start()  # pragma: allowlist secret
    box["ready"].wait()
    sock = socket.create_connection(("127.0.0.1", box["port"]))
    try:
        context.wrap_socket(sock, server_hostname="localhost")
    except ssl.SSLError:
        pass
    else:
        sock.close()
    return _parse_hello(box["hello"])


def _parse_hello(data: bytes) -> tuple[list[int], list[int]]:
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
    groups: list[int] = []
    shares: list[int] = []
    while cursor + 4 <= len(extensions):
        ext_type, ext_len = struct.unpack("!HH", extensions[cursor : cursor + 4])
        cursor += 4
        payload = extensions[cursor : cursor + ext_len]
        cursor += ext_len
        if ext_type == 10:
            list_len = struct.unpack("!H", payload[:2])[0]
            raw = payload[2 : 2 + list_len]
            groups = [struct.unpack("!H", raw[i : i + 2])[0] for i in range(0, len(raw), 2)]
        elif ext_type == 51:
            list_len = struct.unpack("!H", payload[:2])[0]
            raw = payload[2 : 2 + list_len]
            share_at = 0
            while share_at + 4 <= len(raw):
                group_id, share_len = struct.unpack("!HH", raw[share_at : share_at + 4])
                shares.append(group_id)
                share_at += 4 + share_len
    return groups, shares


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


def test_set_groups_is_used_when_the_interpreter_provides_it(monkeypatch: Any) -> None:
    seen: list[str] = []

    def set_groups(self: ssl.SSLContext, groups: str) -> None:
        seen.append(groups)

    def do_not_call_openssl() -> None:
        raise AssertionError("openssl ctrl")

    monkeypatch.setattr(ssl.SSLContext, "set_groups", set_groups, raising=False)  # pragma: allowlist secret
    monkeypatch.setattr("poelis_sdk._transport._openssl_group_api", do_not_call_openssl)
    context = _tls_context()
    assert seen == [_TLS_GROUPS]
    assert "X25519MLKEM768" in seen[0]
    assert "X25519" in seen[0]
    assert context.verify_mode == ssl.CERT_REQUIRED


def test_rejected_group_list_still_handshakes(monkeypatch: Any) -> None:
    monkeypatch.setattr("poelis_sdk._transport._TLS_GROUPS", "not-a-group")
    context = _tls_context()
    groups, _shares = _client_hello(context)
    assert set(groups) & _CLASSICAL


def test_client_hello_offers_hybrid_and_a_classical_group() -> None:
    context = _tls_context()
    fresh = httpx.create_ssl_context()
    assert context.minimum_version == fresh.minimum_version
    assert context.verify_mode == ssl.CERT_REQUIRED
    groups, shares = _client_hello(context)
    assert set(groups) & _CLASSICAL
    openssl_35 = ssl.OPENSSL_VERSION.startswith("OpenSSL") and ssl.OPENSSL_VERSION_INFO >= (3, 5)  # pragma: allowlist secret
    if not openssl_35:
        return
    if _openssl_group_api() is not None or hasattr(ssl.SSLContext, "set_groups"):
        assert groups == [_X25519MLKEM768, _X25519, _SECP256R1, _SECP384R1]
        assert _X25519MLKEM768 in shares
        assert _X25519 in shares
        return
    assert _X25519MLKEM768 in groups
    assert set(groups) & _CLASSICAL


def test_transport_client_uses_the_same_group_policy() -> None:
    transport = Transport("https://api.poelis.com", "k", 5)
    try:
        context = transport._client._transport._pool._ssl_context
        groups, _shares = _client_hello(context)
    finally:
        transport._client.close()
    assert set(groups) & _CLASSICAL
    if ssl.OPENSSL_VERSION.startswith("OpenSSL") and ssl.OPENSSL_VERSION_INFO >= (3, 5):  # pragma: allowlist secret
        assert _X25519MLKEM768 in groups
