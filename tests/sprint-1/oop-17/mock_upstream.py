"""Lightweight zero-dependency HTTP + WebSocket (RFC 6455) mock upstream server.

Runs inside ephemeral containers on `aquacare-net` to verify Kong REST routing
(all 23 OpenAPI operations), X-Correlation-ID propagation, CORS, and WebSocket
echo on `/ws/v1/ponds/{pondId}/live` without depending on real microservices.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import socket
import struct
import sys
import threading

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def _recv_exact(conn: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk:
            raise EOFError("Connection closed")
        buf.extend(chunk)
    return bytes(buf)


def _read_ws_frame(conn: socket.socket) -> tuple[int, bytes]:
    header = _recv_exact(conn, 2)
    b1, b2 = header[0], header[1]
    opcode = b1 & 0x0F
    masked = (b2 & 0x80) != 0
    length = b2 & 0x7F
    if length == 126:
        length = struct.unpack("!H", _recv_exact(conn, 2))[0]
    elif length == 127:
        length = struct.unpack("!Q", _recv_exact(conn, 8))[0]
    mask_key = _recv_exact(conn, 4) if masked else b""
    payload = bytearray(_recv_exact(conn, length))
    if masked:
        for i in range(length):
            payload[i] ^= mask_key[i % 4]
    return opcode, bytes(payload)


def _send_ws_frame(conn: socket.socket, opcode: int, payload: bytes) -> None:
    length = len(payload)
    first_byte = 0x80 | (opcode & 0x0F)
    if length < 126:
        header = struct.pack("!BB", first_byte, length)
    elif length < 65536:
        header = struct.pack("!BBH", first_byte, 126, length)
    else:
        header = struct.pack("!BBQ", first_byte, 127, length)
    conn.sendall(header + payload)


def _read_http_request(conn: socket.socket) -> tuple[str, str, str, dict[str, str], bytes]:
    raw = bytearray()
    while b"\r\n\r\n" not in raw:
        chunk = conn.recv(4096)
        if not chunk:
            raise EOFError("Empty request")
        raw.extend(chunk)
        if len(raw) > 65536:
            break
    head_bytes, rest = bytes(raw).split(b"\r\n\r\n", 1)
    lines = head_bytes.decode("iso-8859-1").split("\r\n")
    method, path, version = lines[0].split(" ", 2)
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    content_length = int(headers.get("content-length", "0") or "0")
    body = bytearray(rest)
    while len(body) < content_length:
        chunk = conn.recv(min(4096, content_length - len(body)))
        if not chunk:
            break
        body.extend(chunk)
    return method, path, version, headers, bytes(body)


def handle_client(conn: socket.socket, service_name: str, port: int) -> None:
    conn.settimeout(15.0)
    try:
        method, path, _version, headers, body = _read_http_request(conn)
        upgrade = headers.get("upgrade", "").lower()
        ws_key = headers.get("sec-websocket-key")
        corr_id = headers.get("x-correlation-id", "")

        if upgrade == "websocket" and ws_key:
            accept = base64.b64encode(
                hashlib.sha1((ws_key + WS_GUID).encode("ascii")).digest()
            ).decode("ascii")
            resp = (
                "HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept}\r\n"
                f"X-Mock-Service: {service_name}\r\n"
                f"X-Mock-Port: {port}\r\n"
                "\r\n"
            )
            conn.sendall(resp.encode("ascii"))
            while True:
                opcode, payload = _read_ws_frame(conn)
                if opcode == 0x8:  # Close
                    _send_ws_frame(conn, 0x8, b"")
                    break
                if opcode == 0x9:  # Ping
                    _send_ws_frame(conn, 0xA, payload)
                    continue
                if opcode == 0x1:  # Text
                    echo_obj = {
                        "service": service_name,
                        "port": port,
                        "path": path,
                        "correlation_id": corr_id,
                        "echo": payload.decode("utf-8", errors="replace"),
                    }
                    _send_ws_frame(
                        conn,
                        0x1,
                        json.dumps(echo_obj, ensure_ascii=False).encode("utf-8"),
                    )
            return

        payload_obj = {
            "service": service_name,
            "port": port,
            "method": method,
            "path": path,
            "correlation_id": corr_id,
            "headers": {
                "x-correlation-id": corr_id,
                "origin": headers.get("origin", ""),
                "idempotency-key": headers.get("idempotency-key", ""),
                "x-step-up-token": headers.get("x-step-up-token", ""),
            },
            "body_length": len(body),
        }
        body_bytes = json.dumps(payload_obj, ensure_ascii=False).encode("utf-8")
        resp = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: application/json; charset=utf-8\r\n"
            f"Content-Length: {len(body_bytes)}\r\n"
            f"X-Mock-Service: {service_name}\r\n"
            f"X-Mock-Port: {port}\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).encode("ascii") + body_bytes
        conn.sendall(resp)
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main() -> None:
    service_name = os.environ.get("MOCK_SERVICE_NAME") or (sys.argv[1] if len(sys.argv) > 1 else "mock-service")
    port = int(os.environ.get("MOCK_PORT") or (sys.argv[2] if len(sys.argv) > 2 else "8080"))

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(64)
    print(f"Mock upstream {service_name} listening on 0.0.0.0:{port}", flush=True)

    while True:
        conn, _addr = srv.accept()
        t = threading.Thread(target=handle_client, args=(conn, service_name, port), daemon=True)
        t.start()


if __name__ == "__main__":
    main()
