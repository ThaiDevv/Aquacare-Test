"""Bộ kiểm thử tự động kiểm chứng hạ tầng Docker Compose OOP-1 (Task Jira OOP-17).

Phạm vi: Kong API Gateway 3.8 (DB-less), RabbitMQ 3.13 Event Bus và Eclipse Mosquitto 2.0 TLS
đối chiếu contracts/openapi.yaml, contracts/asyncapi.yaml và SRS AquaCare.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import struct
import subprocess
import tempfile
import threading
import time
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

TEST_DIR = Path(__file__).resolve().parent
MOCK_SERVER_SCRIPT = TEST_DIR / "mock_upstream.py"

# Cấu hình tài khoản giả lập sinh động lúc chạy (không hardcode mật khẩu trong mã nguồn)
TEST_ENV_VARS = {
    "KONG_HTTP_PORT": "8000",
    "KONG_HTTPS_PORT": "8443",
    "KONG_LOG_LEVEL": "notice",
    "RABBITMQ_DEFAULT_USER": "qa_aquacare_rabbit",
    "RABBITMQ_DEFAULT_PASS": f"qa-rmq-{secrets.token_hex(8)}",
    "RABBITMQ_DEFAULT_VHOST": "/",
    "MOSQUITTO_TLS_PORT": "8883",
    "MQTT_USERNAME": "qa_aquacare_mqtt",
    "MQTT_PASSWORD": f"qa-mqtt-{secrets.token_hex(8)}",
    "MQTT_TLS_EXTRA_SAN": "",
    "MQTT_TLS_HEALTHCHECK_HOST": "",
}

CONTAINERS = (
    "aquacare-api-gateway",
    "aquacare-event-bus",
    "aquacare-mqtt-broker",
)

MOCK_SERVICES: list[tuple[str, int]] = [
    ("svc-identity", 8081),
    ("svc-pond-config", 8082),
    ("svc-iot-device", 8083),
    ("svc-feeding-vision", 8084),
    ("svc-ai-rag", 8085),
    ("svc-commerce-ops", 8086),
    ("svc-notification", 8087),
]

SPA_REQUIRED_HEADERS = [
    "Authorization",
    "Content-Type",
    "Idempotency-Key",
    "X-Correlation-ID",
    "X-Step-Up-Token",
]

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}

CASE_RECORDS: dict[str, dict[str, Any]] = {}


def iso_now() -> str:
    return datetime.now().astimezone().isoformat()


def run_cmd(
    cmd: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 180,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def find_openssl() -> str | None:
    direct = shutil.which("openssl")
    if direct:
        return direct
    candidates = [
        Path(r"D:\TKCSDL\Git\ucrt64\bin\openssl.exe"),
        Path(r"D:\TKCSDL\Git\mingw64\bin\openssl.exe"),
        Path(r"D:\TKCSDL\Git\usr\bin\openssl.exe"),
        Path(r"C:\Program Files\Git\mingw64\bin\openssl.exe"),
        Path(r"C:\Program Files\Git\usr\bin\openssl.exe"),
    ]
    for cand in candidates:
        if cand.is_file():
            res = run_cmd([str(cand), "version"], timeout=10)
            if res.returncode == 0:
                return str(cand)
    return None


def detect_docker_stack() -> dict[str, str]:
    dv = run_cmd(["docker", "version", "--format", "{{.Client.Version}}|{{.Server.Version}}"], timeout=15)
    cv = run_cmd(["docker", "compose", "version"], timeout=15)
    client_ver, server_ver = "unknown", "unknown"
    if dv.returncode == 0 and "|" in dv.stdout.strip():
        client_ver, server_ver = dv.stdout.strip().split("|", 1)
    return {
        "docker_client_version": client_ver,
        "docker_server_version": server_ver,
        "compose_version": cv.stdout.strip() if cv.returncode == 0 else "unknown",
    }


def write_env_file(path: Path, overrides: dict[str, str | None] | None = None) -> None:
    values: dict[str, str | None] = dict(TEST_ENV_VARS)
    if overrides:
        values.update(overrides)
    lines = []
    for k, v in values.items():
        if v is None:
            continue
        lines.append(f"{k}={v}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def copy_infra_workspace(src_root: Path, dst_root: Path) -> None:
    dst_root.mkdir(parents=True, exist_ok=True)
    for rel in ("docker-compose.yml", ".env.example", ".gitignore"):
        src = src_root / rel
        if src.is_file():
            shutil.copy2(src, dst_root / rel)
    shutil.copytree(src_root / "infra", dst_root / "infra")
    if (src_root / "contracts").is_dir():
        shutil.copytree(src_root / "contracts", dst_root / "contracts")


def docker_inspect(target: str) -> dict[str, Any]:
    res = run_cmd(["docker", "inspect", target], timeout=20)
    if res.returncode != 0:
        raise RuntimeError(f"docker inspect {target} failed: {res.stderr}")
    data = json.loads(res.stdout)
    return data[0] if isinstance(data, list) else data


def wait_containers_healthy(names: tuple[str, ...], timeout_sec: float = 120.0) -> tuple[float, dict[str, str]]:
    start = time.monotonic()
    last_states: dict[str, str] = {}
    while time.monotonic() - start <= timeout_sec:
        all_ok = True
        states: dict[str, str] = {}
        for name in names:
            res = run_cmd(
                [
                    "docker",
                    "inspect",
                    "--format",
                    "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}",
                    name,
                ],
                timeout=15,
            )
            if res.returncode != 0:
                states[name] = "missing"
                all_ok = False
                continue
            raw = res.stdout.strip()
            states[name] = raw
            if raw != "running|healthy":
                all_ok = False
        last_states = states
        if all_ok:
            return round(time.monotonic() - start, 3), states
        time.sleep(1.5)
    raise TimeoutError(f"Containers did not become healthy within {timeout_sec}s: {last_states}")


def sample_path_for_openapi(raw_path: str) -> str:
    replacements = {
        "{pondId}": "11111111-1111-4111-8111-111111111111",
        "{channel}": "PH",
        "{relay}": "PUMP",
        "{mac}": "A1:B2:C3:D4:E5:F6",
        "{orderId}": "22222222-2222-4222-8222-222222222222",
    }
    concrete = raw_path
    for token, val in replacements.items():
        concrete = concrete.replace(token, val)
    return "/api/v1" + concrete


def http_request(
    scheme: str,
    host: str,
    port: int,
    method: str,
    path: str,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout: float = 10.0,
) -> tuple[int, dict[str, str], bytes]:
    if scheme == "https":
        ctx = ssl._create_unverified_context()
        conn: http.client.HTTPConnection = http.client.HTTPSConnection(host, port, timeout=timeout, context=ctx)
    else:
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request(method.upper(), path, body=body, headers=headers or {})
        resp = conn.getresponse()
        resp_body = resp.read()
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, resp_headers, resp_body
    finally:
        conn.close()


def ws_roundtrip(
    scheme: str,
    host: str,
    port: int,
    path: str,
    message: str,
    extra_headers: dict[str, str] | None = None,
    timeout: float = 10.0,
) -> dict[str, Any]:
    raw_sock = socket.create_connection((host, port), timeout=timeout)
    sock: socket.socket = raw_sock
    if scheme == "wss":
        ctx = ssl._create_unverified_context()
        sock = ctx.wrap_socket(raw_sock, server_hostname=host)
    sock.settimeout(timeout)
    try:
        key_bytes = os.urandom(16)
        ws_key = base64.b64encode(key_bytes).decode("ascii")
        req_lines = [
            f"GET {path} HTTP/1.1",
            f"Host: {host}:{port}",
            "Upgrade: websocket",
            "Connection: Upgrade",
            f"Sec-WebSocket-Key: {ws_key}",
            "Sec-WebSocket-Version: 13",
        ]
        if extra_headers:
            for k, v in extra_headers.items():
                req_lines.append(f"{k}: {v}")
        req_lines.append("")
        req_lines.append("")
        sock.sendall("\r\n".join(req_lines).encode("ascii"))

        buf = bytearray()
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk:
                raise EOFError("Closed before WS handshake response")
            buf.extend(chunk)
        head_bytes, leftover = bytes(buf).split(b"\r\n\r\n", 1)
        lines = head_bytes.decode("iso-8859-1").split("\r\n")
        status_line = lines[0]
        status_code = int(status_line.split(" ")[1])
        resp_headers: dict[str, str] = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                resp_headers[k.strip().lower()] = v.strip()

        expected_accept = base64.b64encode(
            hashlib.sha1((ws_key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")

        # Send masked RFC 6455 text frame
        payload = message.encode("utf-8")
        mask = os.urandom(4)
        length = len(payload)
        if length < 126:
            frame_hdr = struct.pack("!BB", 0x81, 0x80 | length)
        else:
            frame_hdr = struct.pack("!BBH", 0x81, 0x80 | 126, length)
        masked_payload = bytes(payload[i] ^ mask[i % 4] for i in range(length))
        sock.sendall(frame_hdr + mask + masked_payload)

        # Read server text frame
        rbuf = bytearray(leftover)

        def recv_exact(n: int) -> bytes:
            while len(rbuf) < n:
                c = sock.recv(4096)
                if not c:
                    raise EOFError("Closed while reading WS frame")
                rbuf.extend(c)
            out = bytes(rbuf[:n])
            del rbuf[:n]
            return out

        h = recv_exact(2)
        opcode = h[0] & 0x0F
        plen = h[1] & 0x7F
        if plen == 126:
            plen = struct.unpack("!H", recv_exact(2))[0]
        elif plen == 127:
            plen = struct.unpack("!Q", recv_exact(8))[0]
        echo_bytes = recv_exact(plen)

        # Send close frame cleanly
        close_mask = os.urandom(4)
        try:
            sock.sendall(struct.pack("!BB", 0x88, 0x80) + close_mask)
        except Exception:
            pass

        return {
            "status_code": status_code,
            "status_line": status_line,
            "headers": resp_headers,
            "accept_valid": resp_headers.get("sec-websocket-accept") == expected_accept,
            "opcode": opcode,
            "echo_json": json.loads(echo_bytes.decode("utf-8")),
        }
    finally:
        try:
            sock.close()
        except Exception:
            pass


def rabbitmq_api(
    method: str,
    api_path: str,
    user: str,
    password: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, Any]:
    """Call RabbitMQ Management HTTP API internally inside aquacare-event-bus."""
    script = r"""
import base64, http.client, json, sys
method, path, user, pw, body_json = sys.argv[1:6]
auth = base64.b64encode(f"{user}:{pw}".encode("utf-8")).decode("ascii")
headers = {"Authorization": f"Basic {auth}"}
body = None
if body_json != "__NONE__":
    body = body_json.encode("utf-8")
    headers["Content-Type"] = "application/json"
conn = http.client.HTTPConnection("127.0.0.1", 15672, timeout=15)
conn.request(method, path, body=body, headers=headers)
resp = conn.getresponse()
raw = resp.read().decode("utf-8", errors="replace")
print(json.dumps({"status": resp.status, "body": raw}))
"""
    body_arg = "__NONE__" if body is None else json.dumps(body)
    res = run_cmd(
        [
            "docker",
            "exec",
            "aquacare-event-bus",
            "python3",
            "-c",
            script,
            method,
            api_path,
            user,
            password,
            body_arg,
        ],
        timeout=30,
    )
    if res.returncode != 0:
        raise RuntimeError(f"rabbitmq_api exec failed: {res.stderr}\n{res.stdout}")
    parsed = json.loads(res.stdout.strip().splitlines()[-1])
    status = int(parsed["status"])
    raw_body = parsed["body"]
    try:
        data = json.loads(raw_body) if raw_body else None
    except json.JSONDecodeError:
        data = raw_body
    return status, data


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class TestOOP1DockerComposeInfra(unittest.TestCase):
    """14 ca kiểm thử độc lập bao phủ toàn bộ TC-OOP1-01 đến TC-OOP1-10."""

    source_root: Path
    work_root: Path
    temp_dir_obj: tempfile.TemporaryDirectory[str]
    openssl_bin: str | None
    mock_containers: dict[str, str]
    container_logs_archive: dict[str, str]
    inspect_snapshots: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        src_env = os.environ.get("AQUACARE_SRC")
        if not src_env:
            raise RuntimeError("Biến môi trường AQUACARE_SRC chưa được thiết lập (trỏ tới bản checkout aquacare-oosd).")
        cls.source_root = Path(src_env).resolve()
        if not (cls.source_root / "docker-compose.yml").is_file() or not (cls.source_root / "infra").is_dir():
            raise RuntimeError(f"AQUACARE_SRC không chứa docker-compose.yml và infra/: {cls.source_root}")

        cls.temp_dir_obj = tempfile.TemporaryDirectory(prefix="aquacare-oop17-")
        cls.work_root = Path(cls.temp_dir_obj.name) / "workspace"
        copy_infra_workspace(cls.source_root, cls.work_root)
        cls.openssl_bin = find_openssl()
        cls.mock_containers = {}
        cls.container_logs_archive = {}
        cls.inspect_snapshots = {}

        # Bảo đảm không còn container mock/tạm từ lượt cũ
        cls._cleanup_extra_containers()

    @classmethod
    def tearDownClass(cls) -> None:
        # Lưu log cuối cùng của 3 container chính trước khi dọn dẹp
        for cname in CONTAINERS:
            res = run_cmd(["docker", "logs", cname], timeout=15)
            if res.returncode == 0:
                cls.container_logs_archive[cname] = res.stdout + ("\n--- STDERR ---\n" + res.stderr if res.stderr else "")
        cls._cleanup_extra_containers()
        # Dọn stack compose sạch sẽ (kèm volume tạm của đợt kiểm thử)
        if (cls.work_root / ".env").is_file():
            run_cmd(["docker", "compose", "down", "-v", "--remove-orphans"], cwd=cls.work_root, timeout=60)
        cls.temp_dir_obj.cleanup()

    @classmethod
    def _cleanup_extra_containers(cls) -> None:
        names = [f"qa-oop17-mock-{svc}" for svc, _ in MOCK_SERVICES] + ["qa-oop17-ext-mqtt"]
        for name in names:
            run_cmd(["docker", "rm", "-f", name], timeout=15)
        cls.mock_containers.clear()

    @classmethod
    def _start_mock_service(cls, svc_name: str, port: int) -> str:
        cname = f"qa-oop17-mock-{svc_name}"
        run_cmd(["docker", "rm", "-f", cname], timeout=15)
        res = run_cmd(
            [
                "docker",
                "run",
                "-d",
                "--name",
                cname,
                "--network",
                "aquacare-net",
                "--network-alias",
                svc_name,
                "-v",
                f"{MOCK_SERVER_SCRIPT}:/mock_upstream.py:ro",
                "-e",
                f"MOCK_SERVICE_NAME={svc_name}",
                "-e",
                f"MOCK_PORT={port}",
                "--entrypoint",
                "python3",
                "rabbitmq:3.13-management-alpine",
                "/mock_upstream.py",
            ],
            timeout=30,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Không thể khởi tạo mock container {cname}: {res.stderr}")
        cls.mock_containers[svc_name] = cname
        # Đợi cổng mock lắng nghe sẵn sàng trong container
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            chk = run_cmd(
                [
                    "docker",
                    "exec",
                    cname,
                    "python3",
                    "-c",
                    f"import socket; s=socket.create_connection(('127.0.0.1',{port}),1); s.close()",
                ],
                timeout=10,
            )
            if chk.returncode == 0:
                return cname
            time.sleep(0.3)
        raise TimeoutError(f"Mock service {svc_name}:{port} did not become ready")

    @classmethod
    def _ensure_all_mocks_running(cls) -> None:
        for svc, port in MOCK_SERVICES:
            cname = f"qa-oop17-mock-{svc}"
            chk = run_cmd(["docker", "inspect", "--format", "{{.State.Running}}", cname], timeout=10)
            if chk.returncode != 0 or chk.stdout.strip() != "true":
                cls._start_mock_service(svc, port)

    def _record(
        self,
        case_id: str,
        started_at: str,
        t0: float,
        actual: str,
        details: dict[str, Any] | None = None,
        status: str = "PASSED",
    ) -> None:
        finished_at = iso_now()
        CASE_RECORDS[case_id] = {
            "status": status,
            "actual": actual,
            "started_at": started_at,
            "finished_at": finished_at,
            "duration": round(time.monotonic() - t0, 3),
            "details": details or {},
        }

    # -------------------------------------------------------------------------
    # TC-OOP1-01
    # -------------------------------------------------------------------------
    def test_01_clean_startup_and_restart_recovery(self) -> None:
        cid = "TC-OOP1-01"
        started_at = iso_now()
        t0 = time.monotonic()

        # Bước 1: Sao chép .env.example -> .env với mật khẩu giả lập dành riêng cho kiểm thử
        shutil.copy2(self.work_root / ".env.example", self.work_root / ".env")
        write_env_file(self.work_root / ".env")

        # Đảm bảo môi trường sạch trước khi khởi chạy
        run_cmd(["docker", "compose", "down", "-v", "--remove-orphans"], cwd=self.work_root, timeout=60)

        # Bước 2: Chạy docker compose up -d (build image mosquitto nếu chưa có)
        up_t0 = time.monotonic()
        up_res = run_cmd(["docker", "compose", "up", "-d", "--build"], cwd=self.work_root, timeout=180)
        self.assertEqual(up_res.returncode, 0, f"docker compose up -d thất bại:\n{up_res.stderr}\n{up_res.stdout}")

        startup_sec, startup_states = wait_containers_healthy(CONTAINERS, timeout_sec=120.0)
        total_up_sec = round(time.monotonic() - up_t0, 3)
        self.assertLessEqual(startup_sec, 120.0, f"Khởi chạy vượt quá 120s: {startup_sec}s")

        # Bước 3: Chạy docker compose restart và xác minh phục hồi (healthy)
        rs_t0 = time.monotonic()
        rs_res = run_cmd(["docker", "compose", "restart"], cwd=self.work_root, timeout=120)
        self.assertEqual(rs_res.returncode, 0, f"docker compose restart thất bại:\n{rs_res.stderr}")
        restart_sec, restart_states = wait_containers_healthy(CONTAINERS, timeout_sec=120.0)
        total_restart_sec = round(time.monotonic() - rs_t0, 3)
        self.assertLessEqual(restart_sec, 120.0, f"Phục hồi sau restart vượt quá 120s: {restart_sec}s")

        actual = (
            f"Quy trình 2 lệnh (cp .env.example .env + mật khẩu giả lập -> docker compose up -d): "
            f"cả 3 container đạt running|healthy sau {total_up_sec}s (chờ healthcheck {startup_sec}s <= 120s). "
            f"Sau docker compose restart: cả 3 container phục hồi running|healthy sau {total_restart_sec}s "
            f"(chờ healthcheck {restart_sec}s <= 120s)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "commands_count": 2,
                "total_up_seconds": total_up_sec,
                "health_wait_seconds": startup_sec,
                "startup_states": startup_states,
                "total_restart_seconds": total_restart_sec,
                "restart_health_wait_seconds": restart_sec,
                "restart_states": restart_states,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-02
    # -------------------------------------------------------------------------
    def test_02_host_port_isolation_and_internal_network(self) -> None:
        cid = "TC-OOP1-02"
        started_at = iso_now()
        t0 = time.monotonic()

        kong_info = docker_inspect("aquacare-api-gateway")
        rabbit_info = docker_inspect("aquacare-event-bus")
        mqtt_info = docker_inspect("aquacare-mqtt-broker")
        net_info = docker_inspect("aquacare-net")

        self.inspect_snapshots["kong"] = {
            "PortBindings": kong_info["HostConfig"]["PortBindings"],
            "ExposedPorts": kong_info["Config"].get("ExposedPorts", {}),
            "Env": kong_info["Config"]["Env"],
            "Networks": list(kong_info["NetworkSettings"]["Networks"].keys()),
        }
        self.inspect_snapshots["rabbitmq"] = {
            "PortBindings": rabbit_info["HostConfig"]["PortBindings"],
            "ExposedPorts": rabbit_info["Config"].get("ExposedPorts", {}),
            "Networks": list(rabbit_info["NetworkSettings"]["Networks"].keys()),
        }
        self.inspect_snapshots["mosquitto"] = {
            "PortBindings": mqtt_info["HostConfig"]["PortBindings"],
            "ExposedPorts": mqtt_info["Config"].get("ExposedPorts", {}),
            "Networks": list(mqtt_info["NetworkSettings"]["Networks"].keys()),
        }
        self.inspect_snapshots["network"] = {
            "Name": net_info["Name"],
            "Driver": net_info["Driver"],
            "Containers": [c["Name"] for c in net_info.get("Containers", {}).values()],
        }

        # 1. Kong port bindings & env
        kong_bindings = kong_info["HostConfig"]["PortBindings"] or {}
        self.assertEqual(set(kong_bindings.keys()), {"8000/tcp", "8443/tcp"}, f"Kong mở cổng không đúng: {kong_bindings}")
        self.assertEqual(kong_bindings["8000/tcp"][0]["HostIp"], "127.0.0.1", "Kong 8000 phải bind 127.0.0.1 loopback")
        self.assertEqual(kong_bindings["8000/tcp"][0]["HostPort"], "8000")
        self.assertEqual(kong_bindings["8443/tcp"][0]["HostPort"], "8443")
        self.assertNotIn("8001/tcp", kong_bindings)
        self.assertNotIn("8100/tcp", kong_bindings)

        kong_env = dict(item.split("=", 1) for item in kong_info["Config"]["Env"] if "=" in item)
        self.assertEqual(kong_env.get("KONG_DATABASE"), "off")
        self.assertEqual(kong_env.get("KONG_ADMIN_LISTEN"), "off")
        self.assertEqual(kong_env.get("KONG_STATUS_LISTEN"), "127.0.0.1:8100")

        # Xác nhận 8001/8100 không lắng nghe trên host
        host_closed: dict[int, bool] = {}
        for closed_port in (8001, 8100, 5672, 15672, 1883):
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(1.0)
            try:
                err = s.connect_ex(("127.0.0.1", closed_port))
                host_closed[closed_port] = err != 0
            finally:
                s.close()
        self.assertTrue(all(host_closed.values()), f"Có cổng nội bộ bị mở trên host: {host_closed}")

        # 2. RabbitMQ không mở cổng host
        rabbit_bindings = rabbit_info["HostConfig"]["PortBindings"] or {}
        self.assertEqual(rabbit_bindings, {}, f"RabbitMQ không được mở cổng host: {rabbit_bindings}")
        rabbit_exposed = set((rabbit_info["Config"].get("ExposedPorts") or {}).keys())
        self.assertTrue({"5672/tcp", "15672/tcp"}.issubset(rabbit_exposed), f"RabbitMQ thiếu expose nội bộ: {rabbit_exposed}")

        # 3. Mosquitto chỉ mở 8883 trên host, 1883 chỉ nội bộ
        mqtt_bindings = mqtt_info["HostConfig"]["PortBindings"] or {}
        self.assertEqual(set(mqtt_bindings.keys()), {"8883/tcp"}, f"Mosquitto mở cổng host sai: {mqtt_bindings}")
        self.assertEqual(mqtt_bindings["8883/tcp"][0]["HostPort"], "8883")
        self.assertNotIn("1883/tcp", mqtt_bindings)
        mqtt_exposed = set((mqtt_info["Config"].get("ExposedPorts") or {}).keys())
        self.assertIn("1883/tcp", mqtt_exposed)

        # 4. Mạng nội bộ aquacare-net (bridge)
        self.assertEqual(net_info["Driver"], "bridge")
        net_containers = {c["Name"] for c in (net_info.get("Containers") or {}).values()}
        self.assertTrue(set(CONTAINERS).issubset(net_containers), f"Thiếu container trong aquacare-net: {net_containers}")

        actual = (
            "docker inspect xác nhận: Kong chỉ bind 127.0.0.1:8000 (loopback) và 8443, "
            "KONG_ADMIN_LISTEN=off, KONG_DATABASE=off, không expose 8001/8100 trên host; "
            "RabbitMQ không mở cổng host (5672/15672 chỉ nội bộ); Mosquitto chỉ mở 8883 (1883 chỉ nội bộ); "
            "kiểm tra TCP loopback các cổng 8001/8100/5672/15672/1883 đều đóng; "
            "cả 3 container cùng thuộc mạng bridge aquacare-net."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "kong_bindings": kong_bindings,
                "kong_admin_listen": kong_env.get("KONG_ADMIN_LISTEN"),
                "rabbitmq_bindings": rabbit_bindings,
                "mosquitto_bindings": mqtt_bindings,
                "host_internal_ports_closed": host_closed,
                "network_driver": net_info["Driver"],
                "network_containers": sorted(net_containers),
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-03
    # -------------------------------------------------------------------------
    def test_03_env_fail_fast_and_git_secret_hygiene(self) -> None:
        cid = "TC-OOP1-03"
        started_at = iso_now()
        t0 = time.monotonic()

        required_vars = [
            "RABBITMQ_DEFAULT_USER",
            "RABBITMQ_DEFAULT_PASS",
            "MQTT_USERNAME",
            "MQTT_PASSWORD",
        ]
        clean_env = {k: v for k, v in os.environ.items() if k not in required_vars}
        fail_fast_results: dict[str, Any] = {}

        with tempfile.TemporaryDirectory(prefix="aquacare-oop17-env-") as tmp:
            tmp_dir = Path(tmp) / "envcheck"
            copy_infra_workspace(self.source_root, tmp_dir)

            # 1. Thiếu hẳn file .env
            r_no_env = run_cmd(["docker", "compose", "config"], cwd=tmp_dir, env=clean_env, timeout=30)
            combined_no_env = (r_no_env.stderr + "\n" + r_no_env.stdout).strip()
            self.assertNotEqual(r_no_env.returncode, 0, "Thiếu .env phải thất bại fail-fast")
            self.assertTrue(
                any(v in combined_no_env for v in required_vars),
                f"Thông báo lỗi thiếu .env phải nêu tên biến bắt buộc: {combined_no_env}",
            )
            fail_fast_results["missing_dotenv"] = {
                "exit_code": r_no_env.returncode,
                "message": combined_no_env.splitlines()[0] if combined_no_env else "",
            }

            # 2. Bỏ trống từng biến bắt buộc trong .env
            for var in required_vars:
                write_env_file(tmp_dir / ".env", overrides={var: ""})
                r_empty = run_cmd(["docker", "compose", "config"], cwd=tmp_dir, env=clean_env, timeout=30)
                msg = (r_empty.stderr + "\n" + r_empty.stdout).strip()
                self.assertNotEqual(r_empty.returncode, 0, f"Bỏ trống {var} phải thất bại fail-fast")
                self.assertIn(var, msg, f"Lỗi khi bỏ trống {var} phải nêu đích danh tên biến: {msg}")
                fail_fast_results[f"empty_{var}"] = {
                    "exit_code": r_empty.returncode,
                    "message": msg.splitlines()[0] if msg else "",
                }

                # Cũng kiểm tra khi bỏ hẳn dòng khai báo biến đó khỏi .env
                write_env_file(tmp_dir / ".env", overrides={var: None})
                r_unset = run_cmd(["docker", "compose", "config"], cwd=tmp_dir, env=clean_env, timeout=30)
                msg_unset = (r_unset.stderr + "\n" + r_unset.stdout).strip()
                self.assertNotEqual(r_unset.returncode, 0, f"Thiếu {var} phải thất bại fail-fast")
                self.assertIn(var, msg_unset, f"Lỗi khi thiếu {var} phải nêu đích danh tên biến: {msg_unset}")
                fail_fast_results[f"unset_{var}"] = {
                    "exit_code": r_unset.returncode,
                    "message": msg_unset.splitlines()[0] if msg_unset else "",
                }

        # 3. Kiểm tra .gitignore và không lộ bí mật trong Git repo nguồn OOP-1
        gitignore_text = (self.source_root / ".gitignore").read_text(encoding="utf-8")
        gitignore_lines = [line.strip() for line in gitignore_text.splitlines() if line.strip() and not line.strip().startswith("#")]
        self.assertIn(".env", gitignore_lines, ".gitignore phải chặn .env")
        self.assertIn("*.key", gitignore_lines, ".gitignore phải chặn *.key")

        git_ignore_checks: dict[str, bool] = {}
        for sample_secret in (".env", "infra/.env", "server.key", "ca.pem", "infra/mosquitto/certs/ca.key"):
            gi = run_cmd(["git", "check-ignore", "-q", sample_secret], cwd=self.source_root, timeout=15)
            git_ignore_checks[sample_secret] = gi.returncode == 0
        self.assertTrue(all(git_ignore_checks.values()), f"git check-ignore không chặn đủ tệp bí mật: {git_ignore_checks}")

        ls_res = run_cmd(["git", "ls-files"], cwd=self.source_root, timeout=15)
        self.assertEqual(ls_res.returncode, 0)
        tracked_files = [f.strip() for f in ls_res.stdout.splitlines() if f.strip()]
        leaked_files = [
            f
            for f in tracked_files
            if (
                f.endswith(".env")
                or "/.env." in f
                or f.startswith(".env.")
                or f.endswith(".key")
                or f.endswith(".pem")
            )
            and not f.endswith(".env.example")
        ]
        self.assertEqual(leaked_files, [], f"Phát hiện tệp bí mật trong Git: {leaked_files}")

        actual = (
            "docker compose config thất bại fail-fast (exit!=0) khi thiếu .env và cho cả 4/4 biến bắt buộc "
            "(RABBITMQ_DEFAULT_USER, RABBITMQ_DEFAULT_PASS, MQTT_USERNAME, MQTT_PASSWORD) ở cả 2 trường hợp bỏ trống và bỏ hẳn, "
            "đều nêu đích danh tên biến thiếu. .gitignore chặn đủ .env, infra/.env, *.key, *.pem (xác nhận qua git check-ignore); "
            f"git ls-files ({len(tracked_files)} tệp) có 0 tệp .env/*.key/*.pem bị commit."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "fail_fast": fail_fast_results,
                "git_check_ignore": git_ignore_checks,
                "tracked_files_count": len(tracked_files),
                "leaked_secret_files": leaked_files,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-04
    # -------------------------------------------------------------------------
    def test_04_static_openapi_kong_contract_alignment(self) -> None:
        cid = "TC-OOP1-04"
        started_at = iso_now()
        t0 = time.monotonic()

        openapi_doc = yaml.safe_load((self.work_root / "contracts" / "openapi.yaml").read_text(encoding="utf-8"))
        kong_doc = yaml.safe_load((self.work_root / "infra" / "kong" / "kong.yml").read_text(encoding="utf-8"))

        paths_map: dict[str, Any] = openapi_doc.get("paths", {})
        self.assertEqual(len(paths_map), 20, f"OpenAPI phải có 20 đường dẫn, thấy {len(paths_map)}")

        operations: list[dict[str, str]] = []
        for raw_path, path_item in paths_map.items():
            for method, op in path_item.items():
                if method.lower() in HTTP_METHODS:
                    operations.append(
                        {
                            "method": method.upper(),
                            "path": raw_path,
                            "full_path": sample_path_for_openapi(raw_path),
                            "operationId": op.get("operationId", ""),
                            "x_service": op.get("x-service", ""),
                        }
                    )
        self.assertEqual(len(operations), 23, f"OpenAPI phải có 23 operation, thấy {len(operations)}")

        # Gom toàn bộ routes từ kong.yml và kiểm tra strip_path: false + regex_priority
        flat_routes: list[dict[str, Any]] = []
        priority_by_name: dict[str, int] = {}
        for svc in kong_doc.get("services", []):
            svc_name = svc["name"]
            svc_url = svc["url"]
            for rt in svc.get("routes", []):
                self.assertIs(rt.get("strip_path"), False, f"Route {rt['name']} phải đặt strip_path: false")
                prio = int(rt.get("regex_priority", 0))
                priority_by_name[rt["name"]] = prio
                for p in rt.get("paths", []):
                    self.assertTrue(p.startswith("~"), f"Route {rt['name']} path {p} không dùng regex Kong '~'")
                    flat_routes.append(
                        {
                            "service_name": svc_name,
                            "service_url": svc_url,
                            "route_name": rt["name"],
                            "regex_priority": prio,
                            "pattern": p[1:],
                        }
                    )

        # Kiểm tra độ ưu tiên regex_priority: 200 > 100
        self.assertEqual(priority_by_name.get("pond-config-ponds"), 100)
        for special_route in ("iot-device-pond-telemetry", "iot-device-pond-relays", "feeding-vision-pond-feeding"):
            self.assertEqual(
                priority_by_name.get(special_route),
                200,
                f"Route đặc thù {special_route} phải có regex_priority=200",
            )
        self.assertEqual(priority_by_name.get("iot-device-ws-live"), 200)

        # Sắp xếp giống Kong: regex_priority giảm dần
        sorted_routes = sorted(flat_routes, key=lambda r: -r["regex_priority"])

        def match_kong(req_path: str) -> dict[str, Any] | None:
            for r in sorted_routes:
                if re.search(r["pattern"], req_path):
                    return r
            return None

        # Đối chiếu 1-1 cho toàn bộ 23 operation
        matched_ops: list[dict[str, str]] = []
        for op in operations:
            m = match_kong(op["full_path"])
            self.assertIsNotNone(m, f"Không tìm thấy route Kong khớp {op['method']} {op['full_path']}")
            assert m is not None
            self.assertEqual(
                m["service_name"],
                op["x_service"],
                f"Route lệch dịch vụ cho {op['method']} {op['full_path']}: Kong={m['service_name']} != OpenAPI={op['x_service']}",
            )
            matched_ops.append(
                {
                    "operation": f"{op['method']} {op['path']}",
                    "x_service": op["x_service"],
                    "kong_route": m["route_name"],
                    "kong_url": m["service_url"],
                }
            )

        # Đối chiếu kênh WebSocket /ws/v1/ponds/{pondId}/live
        ws_sample = "/ws/v1/ponds/11111111-1111-4111-8111-111111111111/live"
        ws_match = match_kong(ws_sample)
        self.assertIsNotNone(ws_match, "Thiếu route WebSocket /ws/v1/ponds/{pondId}/live")
        assert ws_match is not None
        self.assertEqual(ws_match["service_name"], "svc-iot-device-ws")
        self.assertEqual(ws_match["service_url"], "http://svc-iot-device:8083")

        # Xác thực cú pháp kong.yml trực tiếp bằng Kong CLI bên trong container
        parse_res = run_cmd(
            ["docker", "exec", "aquacare-api-gateway", "kong", "config", "parse", "/etc/kong/kong.yml"],
            timeout=20,
        )
        self.assertEqual(parse_res.returncode, 0, f"kong config parse thất bại: {parse_res.stderr}")

        actual = (
            f"Đối chiếu tĩnh khớp 100%: 20 đường dẫn / 23 operation trong contracts/openapi.yaml khớp 1-1 với x-service trên "
            f"infra/kong/kong.yml; kênh WebSocket /ws/v1/ponds/{{pondId}}/live khớp svc-iot-device-ws (http://svc-iot-device:8083); "
            f"3 route đặc thù (/telemetry, /relays, /feeding) đều có regex_priority=200 > /ponds/* (100); "
            f"{len(flat_routes)}/{len(flat_routes)} route đặt strip_path=false; kong config parse trả exit=0."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "openapi_paths_count": len(paths_map),
                "openapi_operations_count": len(operations),
                "kong_routes_count": len(flat_routes),
                "priority_by_route": priority_by_name,
                "ws_match": ws_match,
                "matched_operations": matched_ops,
                "kong_config_parse_exit": parse_res.returncode,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-05A
    # -------------------------------------------------------------------------
    def test_05a_live_rest_routing_23_operations(self) -> None:
        cid = "TC-OOP1-05A"
        started_at = iso_now()
        t0 = time.monotonic()

        self._ensure_all_mocks_running()
        # Đợi ngắn để Kong DNS cache cập nhật nếu vừa mới khởi động mock
        time.sleep(1.5)

        openapi_doc = yaml.safe_load((self.work_root / "contracts" / "openapi.yaml").read_text(encoding="utf-8"))
        expected_ports = dict(MOCK_SERVICES)

        results: list[dict[str, Any]] = []
        for raw_path, path_item in openapi_doc["paths"].items():
            concrete_path = sample_path_for_openapi(raw_path)
            for method, op in path_item.items():
                if method.lower() not in HTTP_METHODS:
                    continue
                exp_svc = op["x-service"]
                exp_port = expected_ports[exp_svc]
                for scheme, port in (("http", 8000), ("https", 8443)):
                    body = b'{"qa":true}' if method.lower() in {"post", "put", "patch"} else None
                    hdrs = {"Content-Type": "application/json"} if body else {}
                    status, _rh, rbody = http_request(scheme, "127.0.0.1", port, method, concrete_path, headers=hdrs, body=body)
                    self.assertEqual(
                        status,
                        200,
                        f"{scheme.upper()} {port} {method.upper()} {concrete_path} trả {status}: {rbody!r}",
                    )
                    data = json.loads(rbody.decode("utf-8"))
                    self.assertEqual(data["service"], exp_svc)
                    self.assertEqual(data["port"], exp_port)
                    self.assertEqual(data["method"], method.upper())
                    self.assertEqual(data["path"], concrete_path, "Kong không được strip_path")
                    results.append(
                        {
                            "scheme": scheme,
                            "gateway_port": port,
                            "method": method.upper(),
                            "path": concrete_path,
                            "status": status,
                            "upstream_service": data["service"],
                            "upstream_port": data["port"],
                        }
                    )

        self.assertEqual(len(results), 46)
        actual = (
            "Dựng đủ 7 mock upstream (svc-identity:8081 .. svc-notification:8087) trên aquacare-net: "
            "46/46 yêu cầu thực tế (23 operation x HTTP 8000 và HTTPS 8443) trả HTTP 200 từ đúng dịch vụ và cổng đích "
            "theo x-service và giữ nguyên 100% đường dẫn /api/v1/... (strip_path=false)."
        )
        self._record(cid, started_at, t0, actual, {"total_requests": len(results), "requests": results})

    # -------------------------------------------------------------------------
    # TC-OOP1-05B
    # -------------------------------------------------------------------------
    def test_05b_live_websocket_routing_ws_and_wss(self) -> None:
        cid = "TC-OOP1-05B"
        started_at = iso_now()
        t0 = time.monotonic()

        self._ensure_all_mocks_running()
        ws_path = "/ws/v1/ponds/11111111-1111-4111-8111-111111111111/live"
        ws_results: dict[str, Any] = {}

        for scheme, port in (("ws", 8000), ("wss", 8443)):
            msg = json.dumps({"type": "auth", "token": f"qa-mock-token-{scheme}"})
            res = ws_roundtrip(scheme, "127.0.0.1", port, ws_path, msg)
            self.assertEqual(res["status_code"], 101, f"{scheme.upper()} không trả 101: {res['status_line']}")
            self.assertTrue(res["accept_valid"], f"{scheme.upper()} Sec-WebSocket-Accept không hợp lệ")
            downstream_corr = res["headers"].get("x-correlation-id", "")
            self.assertTrue(downstream_corr, f"{scheme.upper()} thiếu X-Correlation-ID ở response")
            uuid.UUID(downstream_corr)

            echo = res["echo_json"]
            self.assertEqual(echo["service"], "svc-iot-device")
            self.assertEqual(echo["port"], 8083)
            self.assertEqual(echo["path"], ws_path)
            self.assertEqual(echo["echo"], msg)
            self.assertEqual(echo["correlation_id"], downstream_corr)
            ws_results[scheme] = {
                "status_code": res["status_code"],
                "downstream_correlation_id": downstream_corr,
                "upstream_correlation_id": echo["correlation_id"],
                "upstream_service": echo["service"],
                "upstream_port": echo["port"],
                "path": echo["path"],
                "echo_matched": echo["echo"] == msg,
            }

        actual = (
            f"WS (127.0.0.1:8000) và WSS (127.0.0.1:8443) tới {ws_path} đều trả 101 Switching Protocols, "
            f"Sec-WebSocket-Accept hợp lệ, echo hai chiều chính xác từ svc-iot-device:8083 giữ nguyên đường dẫn "
            f"và đồng nhất X-Correlation-ID giữa upstream/downstream (WS={ws_results['ws']['downstream_correlation_id']}, "
            f"WSS={ws_results['wss']['downstream_correlation_id']})."
        )
        self._record(cid, started_at, t0, actual, ws_results)

    # -------------------------------------------------------------------------
    # TC-OOP1-06
    # -------------------------------------------------------------------------
    def test_06_correlation_id_and_cors_for_react_spa(self) -> None:
        cid = "TC-OOP1-06"
        started_at = iso_now()
        t0 = time.monotonic()

        self._ensure_all_mocks_running()

        # 1. Không gửi X-Correlation-ID -> Kong tự sinh UUID đồng nhất upstream/downstream
        st1, hdr1, body1 = http_request("http", "127.0.0.1", 8000, "GET", "/api/v1/ponds")
        self.assertEqual(st1, 200)
        auto_down = hdr1.get("x-correlation-id", "")
        auto_up = json.loads(body1.decode("utf-8"))["correlation_id"]
        self.assertTrue(auto_down, "Kong phải tự sinh X-Correlation-ID")
        uuid.UUID(auto_down)
        self.assertEqual(auto_down, auto_up, "UUID tự sinh phải đồng nhất giữa upstream và downstream")

        # 2. Gửi sẵn X-Correlation-ID tùy chỉnh -> Kong giữ nguyên
        custom_cid = "qa-oop17-custom-corr-20261217"
        st2, hdr2, body2 = http_request(
            "https",
            "127.0.0.1",
            8443,
            "GET",
            "/api/v1/ponds",
            headers={"X-Correlation-ID": custom_cid},
        )
        self.assertEqual(st2, 200)
        self.assertEqual(hdr2.get("x-correlation-id"), custom_cid)
        self.assertEqual(json.loads(body2.decode("utf-8"))["correlation_id"], custom_cid)

        # 3. CORS preflight OPTIONS với Origin: http://localhost:5173
        cors_results: dict[str, Any] = {}
        for scheme, port in (("http", 8000), ("https", 8443)):
            st_opt, hdr_opt, _ = http_request(
                scheme,
                "127.0.0.1",
                port,
                "OPTIONS",
                "/api/v1/ponds",
                headers={
                    "Origin": "http://localhost:5173",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": ", ".join(SPA_REQUIRED_HEADERS),
                },
            )
            self.assertIn(st_opt, (200, 204), f"OPTIONS preflight {scheme} trả {st_opt}")
            acao = hdr_opt.get("access-control-allow-origin", "")
            acah = hdr_opt.get("access-control-allow-headers", "")
            acam = hdr_opt.get("access-control-allow-methods", "")
            self.assertEqual(acao, "*", f"ACAO phải là '*', nhận {acao!r}")
            acah_lower = {h.strip().lower() for h in acah.split(",") if h.strip()}
            for req_h in SPA_REQUIRED_HEADERS:
                self.assertIn(req_h.lower(), acah_lower, f"Thiếu header SPA {req_h} trong {acah!r}")

            # Request thật có Origin để kiểm tra Access-Control-Expose-Headers
            st_get, hdr_get, _ = http_request(
                scheme,
                "127.0.0.1",
                port,
                "GET",
                "/api/v1/ponds",
                headers={"Origin": "http://localhost:5173"},
            )
            self.assertEqual(st_get, 200)
            aceh = hdr_get.get("access-control-expose-headers", "")
            self.assertIn("x-correlation-id", aceh.lower(), f"Thiếu expose X-Correlation-ID trong {aceh!r}")
            self.assertEqual(hdr_get.get("access-control-allow-origin"), "*")
            cors_results[scheme] = {
                "preflight_status": st_opt,
                "allow_origin": acao,
                "allow_headers": acah,
                "allow_methods": acam,
                "expose_headers": aceh,
            }

        actual = (
            f"Không kèm X-Correlation-ID: Kong tự sinh UUID hợp lệ {auto_down} đồng nhất upstream=downstream; "
            f"kèm header tùy chỉnh '{custom_cid}': Kong giữ nguyên upstream=downstream. "
            f"Preflight OPTIONS (Origin: http://localhost:5173) trên cả HTTP 8000 và HTTPS 8443 trả "
            f"Access-Control-Allow-Origin: *, đủ 5 header SPA (Authorization, Content-Type, Idempotency-Key, "
            f"X-Correlation-ID, X-Step-Up-Token) và expose X-Correlation-ID."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "auto_uuid": auto_down,
                "custom_correlation_id": custom_cid,
                "cors": cors_results,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-07
    # -------------------------------------------------------------------------
    def test_07_kong_error_handling_and_dns_refresh(self) -> None:
        cid = "TC-OOP1-07"
        started_at = iso_now()
        t0 = time.monotonic()

        # Thiết lập tiền điều kiện sạch: dịch vụ đích svc-notification CHƯA chạy
        # và Kong chưa có cache DNS dương (TTL 600s) từ test_05a/test_06
        run_cmd(["docker", "rm", "-f", "qa-oop17-mock-svc-notification"], timeout=15)
        self.mock_containers.pop("svc-notification", None)
        rs_kong = run_cmd(["docker", "compose", "restart", "api-gateway"], cwd=self.work_root, timeout=60)
        self.assertEqual(rs_kong.returncode, 0, f"Khởi tạo lại Kong cho tiền điều kiện TC-OOP1-07 thất bại: {rs_kong.stderr}")
        wait_containers_healthy(("aquacare-api-gateway",), timeout_sec=60.0)

        # 1. Route lạ /api/v1/not-found trả 404 trên cả 8000 và 8443
        st404_http, _, _ = http_request("http", "127.0.0.1", 8000, "GET", "/api/v1/not-found")
        st404_https, _, _ = http_request("https", "127.0.0.1", 8443, "GET", "/api/v1/not-found")
        self.assertEqual(st404_http, 404)
        self.assertEqual(st404_https, 404)

        # Ghi nhận StartedAt của Kong để chứng minh KHÔNG restart Kong sau khi bật upstream
        kong_started_before = docker_inspect("aquacare-api-gateway")["State"]["StartedAt"]

        # 2. Gọi /api/v1/alerts khi dịch vụ đích chưa chạy -> trả 502/503 nhanh, không treo
        err_t0 = time.monotonic()
        st_down_http, _, _ = http_request("http", "127.0.0.1", 8000, "GET", "/api/v1/alerts", timeout=8.0)
        st_down_https, _, _ = http_request("https", "127.0.0.1", 8443, "GET", "/api/v1/alerts", timeout=8.0)
        err_elapsed = round(time.monotonic() - err_t0, 3)
        self.assertIn(st_down_http, (502, 503), f"Upstream chưa chạy phải trả 502/503, nhận {st_down_http}")
        self.assertIn(st_down_https, (502, 503), f"Upstream chưa chạy (HTTPS) phải trả 502/503, nhận {st_down_https}")

        # 3. Bật lại mock svc-notification KHÔNG restart Kong -> tự phân giải theo KONG_DNS_NOT_FOUND_TTL=1
        self._start_mock_service("svc-notification", 8087)
        rec_t0 = time.monotonic()
        recovered = False
        st_rec = 0
        rec_body: dict[str, Any] = {}
        while time.monotonic() - rec_t0 <= 8.0:
            st_rec, _, rb = http_request("http", "127.0.0.1", 8000, "GET", "/api/v1/alerts", timeout=5.0)
            if st_rec == 200:
                rec_body = json.loads(rb.decode("utf-8"))
                recovered = True
                break
            time.sleep(0.5)
        rec_elapsed = round(time.monotonic() - rec_t0, 3)
        self.assertTrue(recovered, f"Kong không tự phân giải lại DNS sau khi bật svc-notification (status={st_rec})")
        self.assertEqual(rec_body.get("service"), "svc-notification")
        self.assertEqual(rec_body.get("port"), 8087)

        kong_started_after = docker_inspect("aquacare-api-gateway")["State"]["StartedAt"]
        self.assertEqual(kong_started_before, kong_started_after, "Kong không được restart trong quá trình tự phân giải DNS")

        actual = (
            f"Route lạ /api/v1/not-found trả HTTP 404 (8000) và 404 (8443). "
            f"Khi dịch vụ đích svc-notification chưa chạy, /api/v1/alerts trả {st_down_http} (8000) và {st_down_https} (8443) trong {err_elapsed}s (không treo). "
            f"Sau khi bật mock svc-notification:8087 mà không restart Kong (StartedAt giữ nguyên {kong_started_before}), "
            f"Kong tự phân giải lại DNS (KONG_DNS_NOT_FOUND_TTL=1) và trả HTTP 200 sau {rec_elapsed}s."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "not_found_http": st404_http,
                "not_found_https": st404_https,
                "upstream_down_http": st_down_http,
                "upstream_down_https": st_down_https,
                "upstream_down_elapsed_sec": err_elapsed,
                "dns_recovery_seconds": rec_elapsed,
                "kong_started_at_unchanged": kong_started_before == kong_started_after,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-08A
    # -------------------------------------------------------------------------
    def test_08a_rabbitmq_exchange_and_telemetry_routing(self) -> None:
        cid = "TC-OOP1-08A"
        started_at = iso_now()
        t0 = time.monotonic()

        user = TEST_ENV_VARS["RABBITMQ_DEFAULT_USER"]
        pw = TEST_ENV_VARS["RABBITMQ_DEFAULT_PASS"]

        # 1. Kiểm tra exchange aquacare.events
        st_ex, ex_data = rabbitmq_api("GET", "/api/exchanges/%2F/aquacare.events", user, pw)
        self.assertEqual(st_ex, 200, f"Không tìm thấy exchange aquacare.events: {st_ex} {ex_data}")
        self.assertEqual(ex_data["type"], "topic")
        self.assertIs(ex_data["durable"], True)
        self.assertIs(ex_data["auto_delete"], False)

        # 2. Tạo queue tạm, bind device.telemetry.ingested, publish sự kiện mẫu theo asyncapi.yaml và nhận lại
        qname = "qa.oop17.telemetry.routing"
        try:
            st_q, _ = rabbitmq_api("PUT", f"/api/queues/%2F/{qname}", user, pw, {"durable": False, "auto_delete": False})
            self.assertIn(st_q, (201, 204))
            st_b, _ = rabbitmq_api(
                "POST",
                f"/api/bindings/%2F/e/aquacare.events/q/{qname}",
                user,
                pw,
                {"routing_key": "device.telemetry.ingested"},
            )
            self.assertIn(st_b, (201, 204))

            sample_event = {
                "eventId": str(uuid.uuid4()),
                "eventType": "device.telemetry.ingested",
                "occurredAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "correlationId": str(uuid.uuid4()),
                "pondId": "11111111-1111-4111-8111-111111111111",
                "deviceMac": "A1B2C3D4E5F6",
                "recordedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "isOfflineSynced": False,
                "readings": {"PH": 7.2, "TDS": 450.0, "TEMP": 27.5, "LEVEL": 82.0},
                "relayBitmap": 3,
            }
            st_pub, pub_resp = rabbitmq_api(
                "POST",
                "/api/exchanges/%2F/aquacare.events/publish",
                user,
                pw,
                {
                    "properties": {"content_type": "application/json"},
                    "routing_key": "device.telemetry.ingested",
                    "payload": json.dumps(sample_event),
                    "payload_encoding": "string",
                },
            )
            self.assertEqual(st_pub, 200)
            self.assertTrue(pub_resp.get("routed"), f"Sự kiện không được định tuyến: {pub_resp}")

            st_get, msgs = rabbitmq_api(
                "POST",
                f"/api/queues/%2F/{qname}/get",
                user,
                pw,
                {"count": 5, "ackmode": "ack_requeue_false", "encoding": "auto"},
            )
            self.assertEqual(st_get, 200)
            self.assertEqual(len(msgs), 1, f"Kỳ vọng nhận 1 thông điệp, nhận {len(msgs)}")
            received = json.loads(msgs[0]["payload"])
            self.assertEqual(received["eventId"], sample_event["eventId"])
            self.assertEqual(received["deviceMac"], "A1B2C3D4E5F6")
            self.assertEqual(msgs[0]["routing_key"], "device.telemetry.ingested")
        finally:
            rabbitmq_api("DELETE", f"/api/queues/%2F/{qname}", user, pw)

        actual = (
            "Exchange aquacare.events tồn tại tự động với type=topic, durable=true, auto_delete=false; "
            f"publish sự kiện mẫu device.telemetry.ingested (eventId={sample_event['eventId']}) trả routed=true "
            "và consumer nhận nguyên vẹn 1/1 bản tin JSON khớp schema TelemetryIngested."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "exchange": {
                    "name": ex_data["name"],
                    "type": ex_data["type"],
                    "durable": ex_data["durable"],
                    "auto_delete": ex_data["auto_delete"],
                },
                "routed": pub_resp.get("routed"),
                "received_event_id": received["eventId"],
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-08B
    # -------------------------------------------------------------------------
    def test_08b_rabbitmq_auth_no_guest_and_definitions_security(self) -> None:
        cid = "TC-OOP1-08B"
        started_at = iso_now()
        t0 = time.monotonic()

        user = TEST_ENV_VARS["RABBITMQ_DEFAULT_USER"]
        pw = TEST_ENV_VARS["RABBITMQ_DEFAULT_PASS"]

        # 1. Xác thực hợp lệ, từ chối guest:guest và sai mật khẩu
        st_ok, whoami = rabbitmq_api("GET", "/api/whoami", user, pw)
        self.assertEqual(st_ok, 200)
        self.assertEqual(whoami["name"], user)

        st_guest, _ = rabbitmq_api("GET", "/api/whoami", "guest", "guest")
        self.assertEqual(st_guest, 401, f"guest:guest phải bị từ chối 401, nhận {st_guest}")

        st_bad, _ = rabbitmq_api("GET", "/api/whoami", user, f"invalid-{secrets.token_hex(6)}")
        self.assertEqual(st_bad, 401, f"Sai mật khẩu phải bị từ chối 401, nhận {st_bad}")

        # 2. rabbitmqctl list_users không có guest
        lu_res = run_cmd(
            [
                "docker",
                "exec",
                "aquacare-event-bus",
                "su-exec",
                "rabbitmq",
                "rabbitmqctl",
                "-q",
                "--no-table-headers",
                "list_users",
            ],
            timeout=20,
        )
        self.assertEqual(lu_res.returncode, 0, lu_res.stderr)
        users_lines = [line.strip() for line in lu_res.stdout.splitlines() if line.strip()]
        user_names = [line.split()[0] for line in users_lines]
        self.assertEqual(user_names, [user], f"list_users phải chỉ chứa tài khoản .env: {users_lines}")
        self.assertNotIn("guest", user_names, f"list_users vẫn còn guest: {users_lines}")

        # 3. Kiểm tra quyền 0600 và thuật toán băm sha256 của definitions.generated.json
        stat_res = run_cmd(
            ["docker", "exec", "aquacare-event-bus", "stat", "-c", "%a %U:%G", "/var/lib/rabbitmq/definitions.generated.json"],
            timeout=15,
        )
        self.assertEqual(stat_res.returncode, 0, stat_res.stderr)
        perm_str = stat_res.stdout.strip()
        mode_oct = perm_str.split()[0]
        self.assertEqual(mode_oct, "600", f"definitions.generated.json phải có quyền 0600, thấy {perm_str}")

        cat_res = run_cmd(
            ["docker", "exec", "aquacare-event-bus", "cat", "/var/lib/rabbitmq/definitions.generated.json"],
            timeout=15,
        )
        self.assertEqual(cat_res.returncode, 0)
        defs = json.loads(cat_res.stdout)
        self.assertEqual(len(defs["users"]), 1)
        u0 = defs["users"][0]
        self.assertEqual(u0["name"], user)
        self.assertEqual(u0["hashing_algorithm"], "rabbit_password_hashing_sha256")
        self.assertTrue(u0.get("password_hash"))
        self.assertNotIn("password", u0)
        self.assertNotIn(pw, cat_res.stdout, "Không được lưu mật khẩu dạng rõ trong definitions.generated.json")

        actual = (
            f"Tài khoản .env ({user}) xác thực HTTP 200; guest:guest trả 401; sai mật khẩu trả 401; "
            f"rabbitmqctl list_users chỉ có {user_names} (không có guest); "
            f"/var/lib/rabbitmq/definitions.generated.json có quyền {perm_str} (0600), dùng băm "
            "rabbit_password_hashing_sha256 và không chứa mật khẩu plaintext."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "valid_auth_status": st_ok,
                "guest_auth_status": st_guest,
                "wrong_pass_status": st_bad,
                "list_users": user_names,
                "definitions_perm": perm_str,
                "hashing_algorithm": u0["hashing_algorithm"],
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-08C
    # -------------------------------------------------------------------------
    def test_08c_rabbitmq_durable_persistence_across_down_up(self) -> None:
        cid = "TC-OOP1-08C"
        started_at = iso_now()
        t0 = time.monotonic()

        user = TEST_ENV_VARS["RABBITMQ_DEFAULT_USER"]
        pw = TEST_ENV_VARS["RABBITMQ_DEFAULT_PASS"]

        # 1. Xác nhận tên node là rabbit@event-bus
        st_nodes, nodes_data = rabbitmq_api("GET", "/api/nodes", user, pw)
        self.assertEqual(st_nodes, 200)
        node_names = [n["name"] for n in nodes_data]
        self.assertIn("rabbit@event-bus", node_names, f"Tên node RabbitMQ sai: {node_names}")

        # 2. Tạo queue durable và publish thông điệp persistent (delivery_mode=2)
        qname = "qa.oop17.persist.durable"
        marker = f"persist-{uuid.uuid4()}"
        st_q, _ = rabbitmq_api("PUT", f"/api/queues/%2F/{qname}", user, pw, {"durable": True, "auto_delete": False})
        self.assertIn(st_q, (201, 204))
        st_b, _ = rabbitmq_api(
            "POST",
            f"/api/bindings/%2F/e/aquacare.events/q/{qname}",
            user,
            pw,
            {"routing_key": "qa.persist.check"},
        )
        self.assertIn(st_b, (201, 204))

        st_pub, pub_resp = rabbitmq_api(
            "POST",
            "/api/exchanges/%2F/aquacare.events/publish",
            user,
            pw,
            {
                "properties": {"delivery_mode": 2, "content_type": "application/json"},
                "routing_key": "qa.persist.check",
                "payload": json.dumps({"marker": marker, "delivery_mode": 2}),
                "payload_encoding": "string",
            },
        )
        self.assertEqual(st_pub, 200)
        self.assertTrue(pub_resp.get("routed"))

        # 3. Dọn mock containers trước khi down (tránh network aquacare-net bị bận)
        self._cleanup_extra_containers()

        # 4. Chạy docker compose down && docker compose up -d (giữ volume rabbitmq-data)
        down_res = run_cmd(["docker", "compose", "down"], cwd=self.work_root, timeout=60)
        self.assertEqual(down_res.returncode, 0, f"docker compose down thất bại: {down_res.stderr}")

        up_res = run_cmd(["docker", "compose", "up", "-d"], cwd=self.work_root, timeout=120)
        self.assertEqual(up_res.returncode, 0, f"docker compose up -d sau down thất bại: {up_res.stderr}")
        up_wait, _ = wait_containers_healthy(CONTAINERS, timeout_sec=120.0)

        # 5. Đọc lại queue durable và thông điệp persistent
        try:
            st_q2, qinfo = rabbitmq_api("GET", f"/api/queues/%2F/{qname}", user, pw)
            self.assertEqual(st_q2, 200, f"Queue durable bị mất sau down/up: {st_q2}")
            self.assertIs(qinfo["durable"], True)

            st_get, msgs = rabbitmq_api(
                "POST",
                f"/api/queues/%2F/{qname}/get",
                user,
                pw,
                {"count": 5, "ackmode": "ack_requeue_false", "encoding": "auto"},
            )
            self.assertEqual(st_get, 200)
            self.assertEqual(len(msgs), 1, f"Thông điệp persistent bị mất sau down/up: {msgs}")
            payload_after = json.loads(msgs[0]["payload"])
            self.assertEqual(payload_after["marker"], marker)
            self.assertEqual(msgs[0]["properties"].get("delivery_mode"), 2)
        finally:
            rabbitmq_api("DELETE", f"/api/queues/%2F/{qname}", user, pw)

        actual = (
            f"Node cố định rabbit@event-bus; queue durable '{qname}' và thông điệp persistent "
            f"(delivery_mode=2, marker={marker}) còn nguyên vẹn 100% sau docker compose down && docker compose up -d "
            f"(phục hồi healthy trong {up_wait}s)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "node_names": node_names,
                "queue": qname,
                "marker": marker,
                "recovery_seconds": up_wait,
                "survived_delivery_mode": msgs[0]["properties"].get("delivery_mode"),
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-09A
    # -------------------------------------------------------------------------
    def test_09a_mosquitto_tls_8883_auth_qos1_and_passwd(self) -> None:
        cid = "TC-OOP1-09A"
        started_at = iso_now()
        t0 = time.monotonic()

        user = TEST_ENV_VARS["MQTT_USERNAME"]
        pw = TEST_ENV_VARS["MQTT_PASSWORD"]

        with tempfile.TemporaryDirectory(prefix="aquacare-oop17-certs-") as cert_tmp:
            cert_dir = Path(cert_tmp)
            ca_path = cert_dir / "ca.crt"
            srv_path = cert_dir / "server.crt"

            # Trích xuất ca.crt và server.crt từ container
            cp1 = run_cmd(["docker", "cp", "aquacare-mqtt-broker:/mosquitto/certs/ca.crt", str(ca_path)], timeout=15)
            cp2 = run_cmd(["docker", "cp", "aquacare-mqtt-broker:/mosquitto/certs/server.crt", str(srv_path)], timeout=15)
            self.assertEqual(cp1.returncode, 0, cp1.stderr)
            self.assertEqual(cp2.returncode, 0, cp2.stderr)

            # 1. Kiểm tra SAN của server.crt
            san_cmd = (
                [self.openssl_bin, "x509", "-in", str(srv_path), "-noout", "-ext", "subjectAltName"]
                if self.openssl_bin
                else ["docker", "exec", "aquacare-mqtt-broker", "openssl", "x509", "-in", "/mosquitto/certs/server.crt", "-noout", "-ext", "subjectAltName"]
            )
            san_res = run_cmd(san_cmd, timeout=15)
            self.assertEqual(san_res.returncode, 0, san_res.stderr)
            san_text = san_res.stdout.strip()
            for expected_san in ("DNS:localhost", "DNS:mqtt-broker", "IP Address:127.0.0.1"):
                self.assertIn(expected_san, san_text, f"Thiếu SAN {expected_san} trong: {san_text}")

            # 2. Kết nối TLS 1.2+ tới 127.0.0.1:8883 kèm CA -> thành công
            ctx_ok = ssl.create_default_context(cafile=str(ca_path))
            ctx_ok.minimum_version = ssl.TLSVersion.TLSv1_2
            with socket.create_connection(("127.0.0.1", 8883), timeout=10) as raw_s:
                with ctx_ok.wrap_socket(raw_s, server_hostname="127.0.0.1") as tls_s:
                    negotiated_tls = tls_s.version()
                    peer_cert = tls_s.getpeercert()
            self.assertIn(negotiated_tls, ("TLSv1.2", "TLSv1.3"), f"Phiên bản TLS không đạt 1.2+: {negotiated_tls}")
            self.assertIsNotNone(peer_cert)

            # 3. Kết nối TLS tới 127.0.0.1:8883 THIẾU CA -> thất bại xác minh chứng chỉ
            ctx_no_ca = ssl.create_default_context()
            no_ca_error = ""
            with self.assertRaises(ssl.SSLCertVerificationError) as cm:
                with socket.create_connection(("127.0.0.1", 8883), timeout=10) as raw_s:
                    with ctx_no_ca.wrap_socket(raw_s, server_hostname="localhost"):
                        pass
            no_ca_error = str(cm.exception)

        # 4. Chặn anonymous và sai mật khẩu trên cổng TLS 8883
        anon_res = run_cmd(
            [
                "docker",
                "exec",
                "aquacare-mqtt-broker",
                "mosquitto_pub",
                "-h",
                "127.0.0.1",
                "-p",
                "8883",
                "--cafile",
                "/mosquitto/certs/ca.crt",
                "-t",
                "aquacare/nodes/A1B2C3D4E5F6/telemetry",
                "-m",
                '{"anon":true}',
                "-q",
                "1",
            ],
            timeout=15,
        )
        self.assertNotEqual(anon_res.returncode, 0, "Mosquitto 8883 phải chặn anonymous")

        bad_pw_res = run_cmd(
            [
                "docker",
                "exec",
                "aquacare-mqtt-broker",
                "mosquitto_pub",
                "-h",
                "127.0.0.1",
                "-p",
                "8883",
                "--cafile",
                "/mosquitto/certs/ca.crt",
                "-u",
                user,
                "-P",
                f"invalid-{secrets.token_hex(6)}",
                "-t",
                "aquacare/nodes/A1B2C3D4E5F6/telemetry",
                "-m",
                '{"bad":true}',
                "-q",
                "1",
            ],
            timeout=15,
        )
        self.assertNotEqual(bad_pw_res.returncode, 0, "Mosquitto 8883 phải chặn sai mật khẩu")

        # 5. Pub/Sub QoS 1 hợp lệ qua TLS 8883
        topic = "aquacare/nodes/A1B2C3D4E5F6/telemetry"
        payload = json.dumps(
            {
                "seq": 1,
                "recordedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "readings": {"PH": 7.1, "TDS": 420.0, "TEMP": 28.0, "LEVEL": 80.0},
            }
        )
        sub_out: dict[str, Any] = {}

        def _run_sub() -> None:
            r = run_cmd(
                [
                    "docker",
                    "exec",
                    "aquacare-mqtt-broker",
                    "mosquitto_sub",
                    "-h",
                    "127.0.0.1",
                    "-p",
                    "8883",
                    "--cafile",
                    "/mosquitto/certs/ca.crt",
                    "-u",
                    user,
                    "-P",
                    pw,
                    "-t",
                    topic,
                    "-q",
                    "1",
                    "-C",
                    "1",
                    "-W",
                    "8",
                ],
                timeout=15,
            )
            sub_out["res"] = r

        sub_thread = threading.Thread(target=_run_sub)
        sub_thread.start()
        time.sleep(1.0)

        pub_res = run_cmd(
            [
                "docker",
                "exec",
                "aquacare-mqtt-broker",
                "mosquitto_pub",
                "-h",
                "127.0.0.1",
                "-p",
                "8883",
                "--cafile",
                "/mosquitto/certs/ca.crt",
                "-u",
                user,
                "-P",
                pw,
                "-t",
                topic,
                "-m",
                payload,
                "-q",
                "1",
            ],
            timeout=15,
        )
        sub_thread.join(timeout=12)
        self.assertEqual(pub_res.returncode, 0, f"Publish QoS 1 TLS 8883 thất bại: {pub_res.stderr}")
        sub_res: subprocess.CompletedProcess[str] = sub_out["res"]
        self.assertEqual(sub_res.returncode, 0, f"Subscribe QoS 1 TLS 8883 thất bại: {sub_res.stderr}")
        self.assertEqual(sub_res.stdout.strip(), payload)

        # 6. Kiểm tra /mosquitto/data/passwd quyền 0600 và đã băm
        st_pw = run_cmd(["docker", "exec", "aquacare-mqtt-broker", "stat", "-c", "%a %U:%G", "/mosquitto/data/passwd"], timeout=15)
        self.assertEqual(st_pw.returncode, 0)
        pw_perm = st_pw.stdout.strip()
        self.assertEqual(pw_perm.split()[0], "600", f"passwd phải có quyền 0600, thấy {pw_perm}")

        cat_pw = run_cmd(["docker", "exec", "aquacare-mqtt-broker", "cat", "/mosquitto/data/passwd"], timeout=15)
        self.assertEqual(cat_pw.returncode, 0)
        pw_line = cat_pw.stdout.strip()
        self.assertTrue(pw_line.startswith(f"{user}:$7$"), f"passwd không dùng băm PBKDF2 ($7$): {pw_line[:30]}")
        self.assertNotIn(pw, pw_line)

        actual = (
            f"Cổng 8883 bắt tay thành công {negotiated_tls} với ca.crt (thất bại SSLCertVerificationError khi thiếu CA); "
            f"SAN chứa đủ DNS:localhost, DNS:mqtt-broker, IP Address:127.0.0.1; "
            f"chặn anonymous (exit={anon_res.returncode}) và sai mật khẩu (exit={bad_pw_res.returncode}); "
            f"pub/sub QoS 1 hợp lệ trên '{topic}' nhận nguyên vẹn payload; "
            f"/mosquitto/data/passwd có quyền {pw_perm} (0600) và mật khẩu băm PBKDF2 ($7$)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "negotiated_tls": negotiated_tls,
                "no_ca_error": no_ca_error,
                "san": san_text,
                "anon_exit": anon_res.returncode,
                "wrong_pass_exit": bad_pw_res.returncode,
                "qos1_pubsub_matched": True,
                "file_mode": pw_perm,
                "hash_prefix": pw_line.split(":", 1)[1][:8],
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-09B
    # -------------------------------------------------------------------------
    def test_09b_mosquitto_internal_1883_and_extra_san(self) -> None:
        cid = "TC-OOP1-09B"
        started_at = iso_now()
        t0 = time.monotonic()

        user = TEST_ENV_VARS["MQTT_USERNAME"]
        pw = TEST_ENV_VARS["MQTT_PASSWORD"]

        # 1. Cổng nội bộ 1883 trong mạng aquacare-net: chặn anonymous, nhận user hợp lệ
        anon_1883 = run_cmd(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "aquacare-net",
                "--entrypoint",
                "mosquitto_pub",
                "aquacare-mosquitto:2.0",
                "-h",
                "mqtt-broker",
                "-p",
                "1883",
                "-t",
                "aquacare/internal/test",
                "-m",
                "anon",
                "-q",
                "1",
            ],
            timeout=20,
        )
        self.assertNotEqual(anon_1883.returncode, 0, "Cổng nội bộ 1883 phải chặn anonymous")

        valid_1883 = run_cmd(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "aquacare-net",
                "--entrypoint",
                "mosquitto_pub",
                "aquacare-mosquitto:2.0",
                "-h",
                "mqtt-broker",
                "-p",
                "1883",
                "-u",
                user,
                "-P",
                pw,
                "-t",
                "aquacare/internal/test",
                "-m",
                "ok-internal-1883",
                "-q",
                "1",
            ],
            timeout=20,
        )
        self.assertEqual(valid_1883.returncode, 0, f"Cổng nội bộ 1883 từ chối user hợp lệ: {valid_1883.stderr}")

        # 2. Ghi nhận fingerprint CA & server.crt hiện tại trước khi thêm MQTT_TLS_EXTRA_SAN
        ca_fp_before = run_cmd(
            ["docker", "exec", "aquacare-mqtt-broker", "openssl", "x509", "-in", "/mosquitto/certs/ca.crt", "-noout", "-fingerprint", "-sha256"],
            timeout=15,
        ).stdout.strip()
        srv_serial_before = run_cmd(
            ["docker", "exec", "aquacare-mqtt-broker", "openssl", "x509", "-in", "/mosquitto/certs/server.crt", "-noout", "-serial"],
            timeout=15,
        ).stdout.strip()

        # 3. Thêm MQTT_TLS_EXTRA_SAN và khởi động lại mqtt-broker -> cấp lại server.crt giữ nguyên Dev CA
        extra_san = "DNS:mqtt.aquacare.local,IP:192.168.1.50"
        try:
            write_env_file(self.work_root / ".env", overrides={"MQTT_TLS_EXTRA_SAN": extra_san})
            up_res = run_cmd(["docker", "compose", "up", "-d", "mqtt-broker"], cwd=self.work_root, timeout=60)
            self.assertEqual(up_res.returncode, 0, up_res.stderr)
            wait_containers_healthy(("aquacare-mqtt-broker",), timeout_sec=60.0)

            ca_fp_after = run_cmd(
                ["docker", "exec", "aquacare-mqtt-broker", "openssl", "x509", "-in", "/mosquitto/certs/ca.crt", "-noout", "-fingerprint", "-sha256"],
                timeout=15,
            ).stdout.strip()
            srv_serial_after = run_cmd(
                ["docker", "exec", "aquacare-mqtt-broker", "openssl", "x509", "-in", "/mosquitto/certs/server.crt", "-noout", "-serial"],
                timeout=15,
            ).stdout.strip()
            san_after = run_cmd(
                ["docker", "exec", "aquacare-mqtt-broker", "openssl", "x509", "-in", "/mosquitto/certs/server.crt", "-noout", "-ext", "subjectAltName"],
                timeout=15,
            ).stdout.strip()
            verify_after = run_cmd(
                ["docker", "exec", "aquacare-mqtt-broker", "openssl", "verify", "-CAfile", "/mosquitto/certs/ca.crt", "/mosquitto/certs/server.crt"],
                timeout=15,
            )

            self.assertEqual(ca_fp_before, ca_fp_after, "Dev CA phải được giữ nguyên khi mở rộng MQTT_TLS_EXTRA_SAN")
            self.assertNotEqual(srv_serial_before, srv_serial_after, "server.crt phải được cấp lại với serial mới")
            for entry in ("DNS:localhost", "DNS:mqtt-broker", "IP Address:127.0.0.1", "DNS:mqtt.aquacare.local", "IP Address:192.168.1.50"):
                self.assertIn(entry, san_after, f"SAN sau mở rộng thiếu {entry}: {san_after}")
            self.assertEqual(verify_after.returncode, 0, verify_after.stderr)
        finally:
            # Khôi phục .env mặc định
            write_env_file(self.work_root / ".env")
            run_cmd(["docker", "compose", "up", "-d", "mqtt-broker"], cwd=self.work_root, timeout=60)
            wait_containers_healthy(("aquacare-mqtt-broker",), timeout_sec=60.0)

        # 4. Kiểm tra MQTT_TLS_EXTRA_SAN sai định dạng -> thoát fail-fast (exit != 0)
        bad_san_res = run_cmd(
            [
                "docker",
                "run",
                "--rm",
                "-e",
                f"MQTT_USERNAME={user}",
                "-e",
                f"MQTT_PASSWORD={pw}",
                "-e",
                "MQTT_TLS_EXTRA_SAN=BAD_PREFIX_NO_TYPE",
                "aquacare-mosquitto:2.0",
            ],
            timeout=20,
        )
        self.assertNotEqual(bad_san_res.returncode, 0, "MQTT_TLS_EXTRA_SAN sai định dạng phải thoát fail-fast")
        bad_san_err = (bad_san_res.stderr + "\n" + bad_san_res.stdout).strip()
        self.assertIn("Invalid MQTT_TLS_EXTRA_SAN", bad_san_err)

        actual = (
            f"Cổng nội bộ 1883 trong aquacare-net chặn anonymous (exit={anon_1883.returncode}) và nhận user hợp lệ (exit=0). "
            f"Thêm MQTT_TLS_EXTRA_SAN='{extra_san}': Dev CA giữ nguyên ({ca_fp_before == ca_fp_after}), "
            f"server.crt cấp lại ({srv_serial_before} -> {srv_serial_after}) đủ 5 mục SAN và xác minh CA đạt exit=0. "
            f"Giá trị SAN sai định dạng 'BAD_PREFIX_NO_TYPE' thoát fail-fast (exit={bad_san_res.returncode}) với thông báo lỗi rõ ràng."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "internal_1883_anon_exit": anon_1883.returncode,
                "internal_1883_valid_exit": valid_1883.returncode,
                "ca_fp_before": ca_fp_before,
                "ca_fp_after": ca_fp_after,
                "srv_serial_before": srv_serial_before,
                "srv_serial_after": srv_serial_after,
                "san_after": san_after,
                "invalid_san_exit": bad_san_res.returncode,
                "invalid_san_message": bad_san_err,
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP1-10
    # -------------------------------------------------------------------------
    def test_10_mosquitto_external_ro_certs_dns_only_healthcheck(self) -> None:
        cid = "TC-OOP1-10"
        started_at = iso_now()
        t0 = time.monotonic()

        user = TEST_ENV_VARS["MQTT_USERNAME"]
        pw = TEST_ENV_VARS["MQTT_PASSWORD"]
        ext_cname = "qa-oop17-ext-mqtt"
        dns_host = "mqtt.ext.aquacare.test"

        with tempfile.TemporaryDirectory(prefix="aquacare-oop17-extcert-") as tmp:
            tmp_path = Path(tmp)
            gen_dir = tmp_path / "gen"
            ro_dir = tmp_path / "ro_certs"
            gen_dir.mkdir()
            ro_dir.mkdir()

            # Sinh chứng chỉ CA ngoài + server.crt chỉ có DNS SAN (không có 127.0.0.1)
            # Dùng openssl ngay trong aquacare-mosquitto:2.0 để bảo đảm tương thích chuẩn OpenSSL Linux
            gen_script = f"""
set -eu
openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 30 \
  -subj "/CN=External-QA-CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" \
  -keyout /out/ca.key -out /out/ca.crt
openssl req -newkey rsa:2048 -nodes \
  -subj "/CN={dns_host}" \
  -keyout /out/server.key -out /out/server.csr
cat > /out/ext.cnf <<EOF
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:{dns_host}
EOF
openssl x509 -req -sha256 -days 30 \
  -in /out/server.csr -CA /out/ca.crt -CAkey /out/ca.key -CAcreateserial \
  -extfile /out/ext.cnf -out /out/server.crt
chmod 0644 /out/ca.crt /out/server.crt /out/server.key
"""
            gen_res = run_cmd(
                [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    f"{gen_dir}:/out",
                    "--entrypoint",
                    "sh",
                    "aquacare-mosquitto:2.0",
                    "-c",
                    gen_script,
                ],
                timeout=30,
            )
            self.assertEqual(gen_res.returncode, 0, f"Sinh chứng chỉ ngoài thất bại: {gen_res.stderr}")

            # Chỉ chép ca.crt, server.crt, server.key (KHÔNG có ca.key) vào thư mục mount :ro
            hashes_before: dict[str, str] = {}
            for fname in ("ca.crt", "server.crt", "server.key"):
                shutil.copy2(gen_dir / fname, ro_dir / fname)
                hashes_before[fname] = hashlib.sha256((ro_dir / fname).read_bytes()).hexdigest()
            self.assertFalse((ro_dir / "ca.key").exists())

            run_cmd(["docker", "rm", "-f", ext_cname], timeout=15)
            try:
                start_res = run_cmd(
                    [
                        "docker",
                        "run",
                        "-d",
                        "--name",
                        ext_cname,
                        "-e",
                        f"MQTT_USERNAME={user}",
                        "-e",
                        f"MQTT_PASSWORD={pw}",
                        "-e",
                        "MQTT_TLS_EXTRA_SAN=DNS:should-be-ignored.local",
                        "-e",
                        f"MQTT_TLS_HEALTHCHECK_HOST={dns_host}",
                        "-v",
                        f"{self.work_root / 'infra' / 'mosquitto' / 'mosquitto.conf'}:/mosquitto/config/mosquitto.conf:ro",
                        "-v",
                        f"{self.work_root / 'infra' / 'mosquitto' / 'healthcheck.sh'}:/usr/local/bin/healthcheck.sh:ro",
                        "-v",
                        f"{ro_dir}:/mosquitto/certs:ro",
                        "aquacare-mosquitto:2.0",
                    ],
                    timeout=30,
                )
                self.assertEqual(start_res.returncode, 0, f"Khởi chạy Mosquitto mount :ro thất bại: {start_res.stderr}")

                # Đợi broker sẵn sàng và chạy healthcheck.sh
                hc_exit = -1
                hc_res = None
                for _ in range(15):
                    hc_res = run_cmd(["docker", "exec", ext_cname, "sh", "/usr/local/bin/healthcheck.sh"], timeout=15)
                    hc_exit = hc_res.returncode
                    if hc_exit == 0:
                        break
                    time.sleep(1.0)
                self.assertEqual(
                    hc_exit,
                    0,
                    f"healthcheck.sh với chứng chỉ ngoài DNS-only thất bại (exit={hc_exit}): {hc_res.stderr if hc_res else ''}",
                )

                # Cũng xác minh healthcheck.sh chế độ auto-detect khi MQTT_TLS_HEALTHCHECK_HOST rỗng
                hc_auto = run_cmd(
                    ["docker", "exec", "-e", "MQTT_TLS_HEALTHCHECK_HOST=", ext_cname, "sh", "/usr/local/bin/healthcheck.sh"],
                    timeout=15,
                )
                self.assertEqual(hc_auto.returncode, 0, f"healthcheck.sh auto-detect DNS SAN thất bại: {hc_auto.stderr}")

                # Kiểm tra log có thông báo bỏ qua MQTT_TLS_EXTRA_SAN
                logs_res = run_cmd(["docker", "logs", ext_cname], timeout=15)
                logs_text = logs_res.stdout + "\n" + logs_res.stderr
                self.assertIn("ignoring MQTT_TLS_EXTRA_SAN", logs_text, f"Log không ghi nhận bỏ qua MQTT_TLS_EXTRA_SAN: {logs_text}")

                # Kiểm tra chứng chỉ trong /mosquitto/certs không bị ghi đè và không có ca.key
                hashes_after: dict[str, str] = {}
                for fname in ("ca.crt", "server.crt", "server.key"):
                    cat_f = run_cmd(["docker", "exec", ext_cname, "cat", f"/mosquitto/certs/{fname}"], timeout=15)
                    self.assertEqual(cat_f.returncode, 0)
                    hashes_after[fname] = hashlib.sha256(cat_f.stdout.encode("utf-8")).hexdigest()
                # So sánh trực tiếp nội dung trên host (tránh khác biệt newline)
                hashes_host_after = {
                    fname: hashlib.sha256((ro_dir / fname).read_bytes()).hexdigest()
                    for fname in ("ca.crt", "server.crt", "server.key")
                }
                self.assertEqual(hashes_before, hashes_host_after, "Tệp chứng chỉ ngoài bị thay đổi!")

                ca_key_chk = run_cmd(["docker", "exec", ext_cname, "test", "-f", "/mosquitto/certs/ca.key"], timeout=10)
                self.assertNotEqual(ca_key_chk.returncode, 0, "Không được tạo thêm ca.key trong /mosquitto/certs:ro")

                san_ext = run_cmd(
                    ["docker", "exec", ext_cname, "openssl", "x509", "-in", "/mosquitto/certs/server.crt", "-noout", "-ext", "subjectAltName"],
                    timeout=15,
                ).stdout.strip()
                self.assertIn(f"DNS:{dns_host}", san_ext)
                self.assertNotIn("should-be-ignored.local", san_ext)
                self.assertNotIn("127.0.0.1", san_ext)
            finally:
                run_cmd(["docker", "rm", "-f", ext_cname], timeout=15)

        actual = (
            f"Mount /mosquitto/certs:ro chỉ gồm ca.crt, server.crt (DNS-only SAN: DNS:{dns_host}, không có 127.0.0.1), "
            f"server.key (không có ca.key) kèm MQTT_TLS_HEALTHCHECK_HOST={dns_host} và MQTT_TLS_EXTRA_SAN=DNS:should-be-ignored.local: "
            f"entrypoint giữ nguyên 100% SHA-256 3 tệp chứng chỉ, ghi log bỏ qua MQTT_TLS_EXTRA_SAN, "
            f"healthcheck.sh đạt exit=0 (cả khi đặt MQTT_TLS_HEALTHCHECK_HOST lẫn auto-detect DNS SAN)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "dns_host": dns_host,
                "hashes_unchanged": hashes_before == hashes_host_after,
                "healthcheck_explicit_exit": hc_exit,
                "healthcheck_autodetect_exit": hc_auto.returncode,
                "san": san_ext,
                "ignored_extra_san_logged": "ignoring MQTT_TLS_EXTRA_SAN" in logs_text,
            },
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
