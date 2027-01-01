#!/usr/bin/env python3
"""Tự động chạy TC-INFRA-06.01 và TC-OOP33-BROKER-01 trên broker Mosquitto thật (Docker).

Không cần phần cứng ESP32-S3. Build trực tiếp image từ `infra/mosquitto/` của repo,
khởi chạy container cô lập với mật khẩu ngẫu nhiên trong RAM, che toàn bộ bí mật
trước khi ghi log/JSON bằng chứng và luôn dọn dẹp container/network sau khi chạy.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt
import yaml

VN_TZ = timezone(timedelta(hours=7))


def now_iso() -> str:
    return datetime.now(VN_TZ).isoformat(timespec="milliseconds")


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def redact(text: str, secret_values: list[str]) -> str:
    out = text
    for sec in secret_values:
        if sec:
            out = out.replace(sec, "***REDACTED***")
    # Redact CLI -P <pass> patterns just in case
    out = re.sub(r"(-P\s+)(\S+)", r"\1***REDACTED***", out)
    # Normalize ephemeral local temp directory paths so logs stay portable and clean
    out = re.sub(r"[A-Za-z]:\\[^\s:]+\\oop68-certs-[^\s\\:]+", "<TMP_CERT_DIR>", out)
    return out


def run_cmd(
    args: list[str],
    *,
    timeout: int = 120,
    secret_values: list[str] | None = None,
) -> dict[str, Any]:
    t0 = time.monotonic()
    proc = subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    elapsed = round(time.monotonic() - t0, 3)
    secrets_list = secret_values or []
    return {
        "command": redact(" ".join(args), secrets_list),
        "returncode": proc.returncode,
        "stdout": redact(proc.stdout.strip(), secrets_list),
        "stderr": redact(proc.stderr.strip(), secrets_list),
        "elapsed_sec": elapsed,
    }


def wait_container_healthy(container_name: str, timeout_sec: float = 45.0) -> str:
    deadline = time.monotonic() + timeout_sec
    last_status = "unknown"
    while time.monotonic() < deadline:
        res = run_cmd(
            ["docker", "inspect", "--format", "{{.State.Health.Status}}", container_name],
            timeout=15,
        )
        if res["returncode"] == 0:
            last_status = res["stdout"].strip()
            if last_status == "healthy":
                return last_status
        time.sleep(0.5)
    raise RuntimeError(f"Container {container_name} không đạt healthy trong {timeout_sec}s (status={last_status})")


def get_container_ip(container_name: str, network_name: str) -> str:
    res = run_cmd(
        [
            "docker",
            "inspect",
            "--format",
            f"{{{{(index .NetworkSettings.Networks \"{network_name}\").IPAddress}}}}",
            container_name,
        ],
        timeout=15,
    )
    ip = res["stdout"].strip()
    if res["returncode"] != 0 or not ip:
        raise RuntimeError(f"Không lấy được IP container {container_name}: {res}")
    return ip


def validate_asyncapi_mqtt_messages(asyncapi_path: Path, samples: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Đối chiếu payload MQTT thực tế với định nghĩa components.messages trong contracts/asyncapi.yaml."""
    spec = yaml.safe_load(asyncapi_path.read_text(encoding="utf-8"))
    messages = spec["components"]["messages"]
    results: dict[str, Any] = {}

    def check_payload(msg_name: str, payload: dict[str, Any]) -> list[str]:
        errs: list[str] = []
        schema = messages[msg_name]["payload"]
        for req in schema.get("required", []):
            if req not in payload:
                errs.append(f"missing required field '{req}'")
        props = schema.get("properties", {})
        for key, val in payload.items():
            if key not in props:
                errs.append(f"unexpected field '{key}'")
                continue
            expected_type = props[key].get("type")
            if expected_type == "integer":
                if not isinstance(val, int) or isinstance(val, bool):
                    errs.append(f"field '{key}' expected integer, got {type(val).__name__}")
            elif expected_type == "string":
                if not isinstance(val, str):
                    errs.append(f"field '{key}' expected string, got {type(val).__name__}")
                if props[key].get("format") == "date-time":
                    try:
                        datetime.fromisoformat(val.replace("Z", "+00:00"))
                    except ValueError:
                        errs.append(f"field '{key}' invalid ISO date-time: {val!r}")
            elif expected_type == "boolean":
                if not isinstance(val, bool):
                    errs.append(f"field '{key}' expected boolean, got {type(val).__name__}")
            elif expected_type == "object":
                if not isinstance(val, dict):
                    errs.append(f"field '{key}' expected object, got {type(val).__name__}")
            elif expected_type == "array":
                if not isinstance(val, list):
                    errs.append(f"field '{key}' expected array, got {type(val).__name__}")
        return errs

    for msg_name, payload in samples.items():
        errs = check_payload(msg_name, payload)
        results[msg_name] = {"valid": len(errs) == 0, "errors": errs, "sample": payload}
    return results


class MqttCollector:
    """Thu nhận bản tin MQTT qua TLS 8883 bằng paho-mqtt (event-driven, không hard sleep)."""

    def __init__(self, host: str, port: int, ca_path: Path, username: str, password: str, client_id: str) -> None:
        self.host = host
        self.port = port
        self.ca_path = ca_path
        self.username = username
        self.password = password
        self.client_id = client_id
        self.connected_event = threading.Event()
        self.subscribe_event = threading.Event()
        self.connect_rc: int | None = None
        self.messages: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            protocol=mqtt.MQTTv311,
        )
        self.client.username_pw_set(username, password)
        self.client.tls_set(ca_certs=str(ca_path), tls_version=ssl.PROTOCOL_TLS_CLIENT)
        self.client.tls_insecure_set(False)
        self.client.on_connect = self._on_connect
        self.client.on_subscribe = self._on_subscribe
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        self.connect_rc = reason_code.value if hasattr(reason_code, "value") else int(reason_code)
        self.connected_event.set()

    def _on_subscribe(self, client, userdata, mid, reason_code_list, properties) -> None:
        self.subscribe_event.set()

    def _on_message(self, client, userdata, msg) -> None:
        with self._cond:
            self.messages.append(
                {
                    "topic": msg.topic,
                    "payload": msg.payload.decode("utf-8", errors="replace"),
                    "qos": msg.qos,
                    "retain": msg.retain,
                    "received_at": now_iso(),
                }
            )
            self._cond.notify_all()

    def connect(self, topics: list[tuple[str, int]] | None = None, timeout: float = 10.0) -> None:
        self.client.connect(self.host, self.port, keepalive=30)
        self.client.loop_start()
        if not self.connected_event.wait(timeout):
            raise TimeoutError(f"MQTT client {self.client_id} connect timeout")
        if self.connect_rc != 0:
            raise RuntimeError(f"MQTT client {self.client_id} connect failed rc={self.connect_rc}")
        if topics:
            self.subscribe_event.clear()
            self.client.subscribe(topics)
            if not self.subscribe_event.wait(timeout):
                raise TimeoutError(f"MQTT client {self.client_id} subscribe timeout")

    def publish_and_wait(self, topic: str, payload: str, qos: int = 1, timeout: float = 8.0) -> None:
        info = self.client.publish(topic, payload, qos=qos, retain=False)
        info.wait_for_publish(timeout=timeout)

    def wait_for_message(self, topic: str, needle: str, timeout: float = 3.0) -> dict[str, Any] | None:
        deadline = time.monotonic() + timeout
        with self._cond:
            while True:
                for m in self.messages:
                    if m["topic"] == topic and needle in m["payload"]:
                        return m
                rem = deadline - time.monotonic()
                if rem <= 0:
                    return None
                self._cond.wait(timeout=rem)

    def close(self) -> None:
        try:
            self.client.disconnect()
        finally:
            self.client.loop_stop()


def try_paho_connect(
    host: str,
    port: int,
    *,
    ca_path: Path | None,
    use_tls: bool,
    username: str | None,
    password: str | None,
    client_id: str,
    timeout: float = 8.0,
) -> dict[str, Any]:
    evt = threading.Event()
    state: dict[str, Any] = {"connected": False, "rc": None, "error": None}

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
        protocol=mqtt.MQTTv311,
    )
    if username is not None:
        client.username_pw_set(username, password)
    if use_tls:
        if ca_path is not None:
            client.tls_set(ca_certs=str(ca_path), tls_version=ssl.PROTOCOL_TLS_CLIENT)
        else:
            # Dùng hệ thống CA mặc định (không cung cấp ca.crt của broker tự ký)
            client.tls_set(tls_version=ssl.PROTOCOL_TLS_CLIENT)
        client.tls_insecure_set(False)

    def on_connect(c, userdata, flags, reason_code, properties):
        rc_val = reason_code.value if hasattr(reason_code, "value") else int(reason_code)
        state["rc"] = rc_val
        state["connected"] = rc_val == 0
        if rc_val != 0:
            state["error"] = f"MQTT CONNACK rejected: {reason_code}"
        evt.set()

    client.on_connect = on_connect
    try:
        client.connect(host, port, keepalive=15)
        client.loop_start()
        if not evt.wait(timeout):
            state["error"] = "connect_timeout_or_closed"
    except Exception as exc:  # noqa: BLE001
        state["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        try:
            client.disconnect()
        except Exception:  # noqa: BLE001
            pass
        try:
            client.loop_stop()
        except Exception:  # noqa: BLE001
            pass
    return state


def main() -> int:
    ap = argparse.ArgumentParser(description="Chạy TC-INFRA-06.01 và TC-OOP33-BROKER-01 trên Mosquitto Docker.")
    ap.add_argument("--out-dir", type=Path, required=True, help="Thư mục RUN để lưu bằng chứng")
    args = ap.parse_args()

    root = repo_root()
    out_dir: Path = args.out_dir.resolve()
    infra_dir = out_dir / "TC-INFRA-06.01"
    broker_dir = out_dir / "TC-OOP33-BROKER-01"
    infra_dir.mkdir(parents=True, exist_ok=True)
    broker_dir.mkdir(parents=True, exist_ok=True)

    run_suffix = secrets.token_hex(4)
    image_tag = f"aquacare-mosquitto-oop68:{run_suffix}"
    network_name = f"oop68-net-{run_suffix}"
    broker_name = f"oop68-mosquitto-{run_suffix}"
    host_port = find_free_port()

    # Sinh mật khẩu động tạm thời trong RAM (không lưu hardcode, không xuất ra log)
    svc_user = "aquacare_svc_qa"
    svc_pass = f"SvcQa_{secrets.token_hex(12)}"
    mac_a = "441BF6FDCA24"
    pass_a = f"NodeA_{secrets.token_hex(12)}"
    mac_b = "552CA7EDDB35"
    pass_b = f"NodeB_{secrets.token_hex(12)}"
    wrong_pass = f"Wrong_{secrets.token_hex(8)}"
    secret_list = [svc_pass, pass_a, pass_b, wrong_pass]

    extra_san_dns = "mqtt-qa.aquacare.local"
    extra_san_value = f"DNS:{extra_san_dns},IP:127.0.0.1"
    node_accounts_env = f"{mac_a}:{pass_a},{mac_b}:{pass_b}"

    infra_started = now_iso()
    infra_t0 = time.monotonic()

    try:
        with tempfile.TemporaryDirectory(prefix="oop68-certs-") as tmp:
            tmp_path = Path(tmp)
            ca_file = tmp_path / "ca.crt"
            wrong_ca_file = tmp_path / "wrong-ca.crt"

            # 1. Stage infra/mosquitto sang thư mục tạm và chuẩn hóa LF cho *.sh/*.conf (tránh lỗi CRLF khi build Docker trên Windows)
            ctx_dir = tmp_path / "mosquitto_ctx"
            ctx_dir.mkdir(parents=True, exist_ok=True)
            for src_file in (root / "infra" / "mosquitto").iterdir():
                if src_file.is_file():
                    raw_bytes = src_file.read_bytes().replace(b"\r\n", b"\n")
                    (ctx_dir / src_file.name).write_bytes(raw_bytes)

            build_res = run_cmd(
                ["docker", "build", "-t", image_tag, str(ctx_dir)],
                timeout=180,
                secret_values=secret_list,
            )
            if build_res["returncode"] != 0:
                raise RuntimeError(f"Docker build Mosquitto thất bại: {build_res['stderr']}")

            # 2. Tạo network & khởi chạy broker
            net_res = run_cmd(["docker", "network", "create", network_name], timeout=30)
            if net_res["returncode"] != 0:
                raise RuntimeError(f"Tạo Docker network thất bại: {net_res['stderr']}")

            start_res = run_cmd(
                [
                    "docker",
                    "run",
                    "-d",
                    "--name",
                    broker_name,
                    "--network",
                    network_name,
                    "-p",
                    f"127.0.0.1:{host_port}:8883",
                    "-e",
                    f"MQTT_USERNAME={svc_user}",
                    "-e",
                    f"MQTT_PASSWORD={svc_pass}",
                    "-e",
                    f"MQTT_NODE_ACCOUNTS={node_accounts_env}",
                    "-e",
                    f"MQTT_TLS_EXTRA_SAN={extra_san_value}",
                    "--health-cmd",
                    "sh /usr/local/bin/healthcheck.sh",
                    "--health-interval=2s",
                    "--health-timeout=5s",
                    "--health-retries=15",
                    image_tag,
                ],
                timeout=60,
                secret_values=secret_list,
            )
            if start_res["returncode"] != 0:
                raise RuntimeError(f"Khởi chạy Mosquitto thất bại: {start_res['stderr']}")

            health = wait_container_healthy(broker_name, timeout_sec=45.0)
            broker_ip = get_container_ip(broker_name, network_name)

            # Copy public CA cert tạm ra ngoài (không commit, chỉ trích metadata)
            cp_res = run_cmd(["docker", "cp", f"{broker_name}:/mosquitto/certs/ca.crt", str(ca_file)], timeout=30)
            if cp_res["returncode"] != 0 or not ca_file.is_file():
                raise RuntimeError(f"Không trích xuất được ca.crt: {cp_res}")

            # Lấy metadata chứng chỉ (subject, issuer, SAN, SHA256 fingerprint — không lộ private key)
            cert_meta = run_cmd(
                [
                    "docker",
                    "exec",
                    broker_name,
                    "sh",
                    "-c",
                    "openssl x509 -in /mosquitto/certs/server.crt -noout -subject -issuer -dates -fingerprint -sha256 -ext subjectAltName",
                ],
                timeout=20,
            )

            # Tạo một CA giả tự sinh khác chuỗi (trong container tạm, lưu ra tmp_path, xóa khi kết thúc)
            wrong_ca_cmd = run_cmd(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--entrypoint",
                    "sh",
                    image_tag,
                    "-c",
                    "openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 1 -subj '/CN=Wrong-Fake-CA' "
                    "-keyout /tmp/w.key -out /tmp/w.crt >/dev/null 2>&1 && cat /tmp/w.crt",
                ],
                timeout=30,
            )
            wrong_ca_file.write_text(wrong_ca_cmd["stdout"] + "\n", encoding="utf-8")

            # =====================================================================
            # PHẦN 1: TC-INFRA-06.01 (4 biến thể A, B, C, D đúng docs/testing/test-cases/INFRA.md)
            # =====================================================================
            infra_variants: dict[str, Any] = {}

            # Biến thể A: đúng CA, tên localhost, đúng tài khoản -> PHẢI THÀNH CÔNG
            probe_payload_a = json.dumps({"probe": "TC-INFRA-06.01-A", "ts": now_iso()})
            # Mở subscriber service trên host lắng nghe để xác nhận bản tin thực sự tới
            sub_svc_infra = MqttCollector("localhost", host_port, ca_file, svc_user, svc_pass, f"sub-infra-{run_suffix}")
            sub_svc_infra.connect([(f"aquacare/nodes/{mac_a}/heartbeat", 0)])
            try:
                pub_a = run_cmd(
                    [
                        "docker",
                        "exec",
                        broker_name,
                        "mosquitto_pub",
                        "-h",
                        "localhost",
                        "-p",
                        "8883",
                        "--cafile",
                        "/mosquitto/certs/ca.crt",
                        "-u",
                        mac_a,
                        "-P",
                        pass_a,
                        "-t",
                        f"aquacare/nodes/{mac_a}/heartbeat",
                        "-m",
                        probe_payload_a,
                        "-q",
                        "0",
                        "-d",
                    ],
                    timeout=20,
                    secret_values=secret_list,
                )
                recv_a = sub_svc_infra.wait_for_message(f"aquacare/nodes/{mac_a}/heartbeat", "TC-INFRA-06.01-A", timeout=5.0)
                infra_variants["A_valid_ca_localhost"] = {
                    "description": "Đúng CA (ca.crt), tên localhost, đúng tài khoản MAC",
                    "expected": "Publish thành công (exit 0) và subscriber nhận được tin",
                    "mosquitto_pub": pub_a,
                    "subscriber_received": recv_a is not None,
                    "passed": pub_a["returncode"] == 0 and recv_a is not None,
                }
            finally:
                sub_svc_infra.close()

            # Biến thể B: đúng CA, tên khong-co.example (phân giải qua --add-host) -> PHẢI LỖI TÊN MÁY CHỦ
            pub_b = run_cmd(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    network_name,
                    "--add-host",
                    f"khong-co.example:{broker_ip}",
                    "--entrypoint",
                    "mosquitto_pub",
                    "-v",
                    f"{ca_file}:/tmp/ca.crt:ro",
                    image_tag,
                    "-h",
                    "khong-co.example",
                    "-p",
                    "8883",
                    "--cafile",
                    "/tmp/ca.crt",
                    "-u",
                    mac_a,
                    "-P",
                    pass_a,
                    "-t",
                    f"aquacare/nodes/{mac_a}/heartbeat",
                    "-m",
                    '{"probe":"TC-INFRA-06.01-B"}',
                    "-d",
                ],
                timeout=20,
                secret_values=secret_list,
            )
            combined_b = f"{pub_b['stdout']}\n{pub_b['stderr']}".lower()
            infra_variants["B_valid_ca_wrong_hostname"] = {
                "description": "Đúng CA, tên khong-co.example (đã --add-host về IP broker)",
                "expected": "Bị từ chối do sai tên máy chủ / SAN mismatch (exit != 0)",
                "mosquitto_pub": pub_b,
                "passed": pub_b["returncode"] != 0
                and ("certificate" in combined_b or "verify" in combined_b or "tls" in combined_b or "ssl" in combined_b),
            }

            # Biến thể C: không đưa CA (TLS mặc định hệ thống, không truyền ca.crt) -> PHẢI LỖI CHỨNG CHỈ
            pub_c = run_cmd(
                [
                    "docker",
                    "exec",
                    broker_name,
                    "mosquitto_pub",
                    "-h",
                    "localhost",
                    "-p",
                    "8883",
                    "--capath",
                    "/etc/ssl/certs",
                    "-u",
                    mac_a,
                    "-P",
                    pass_a,
                    "-t",
                    f"aquacare/nodes/{mac_a}/heartbeat",
                    "-m",
                    '{"probe":"TC-INFRA-06.01-C"}',
                    "-d",
                ],
                timeout=20,
                secret_values=secret_list,
            )
            paho_c = try_paho_connect(
                "localhost",
                host_port,
                ca_path=None,
                use_tls=True,
                username=mac_a,
                password=pass_a,
                client_id=f"infra-c-{run_suffix}",
            )
            combined_c = f"{pub_c['stdout']}\n{pub_c['stderr']}".lower()
            infra_variants["C_tls_without_ca"] = {
                "description": "Kết nối TLS tới localhost:8883 nhưng không đưa ca.crt",
                "expected": "Bị từ chối do lỗi xác minh chứng chỉ tự ký (exit != 0)",
                "mosquitto_pub": pub_c,
                "paho_check": paho_c,
                "passed": pub_c["returncode"] != 0
                and (not paho_c["connected"])
                and ("certificate" in combined_c or "verify" in combined_c or "ssl" in combined_c or "tls" in combined_c),
            }

            # Biến thể D: kết nối không TLS (plain TCP) vào cổng 8883 -> PHẢI KHÔNG KẾT NỐI ĐƯỢC
            # Lưu ý: mosquitto_pub 2.0 tự bật TLS mặc định khi cổng là 8883, nên ngoài mosquitto_pub
            # ta xác minh rõ ràng bằng plain TCP MQTT client (paho-mqtt không bật TLS) để đảm bảo
            # gói MQTT CONNECT dạng rõ (0x10...) bị listener TLS 8883 từ chối (wrong version number).
            pub_d = run_cmd(
                [
                    "docker",
                    "exec",
                    broker_name,
                    "mosquitto_pub",
                    "-h",
                    "localhost",
                    "-p",
                    "8883",
                    "-u",
                    mac_a,
                    "-P",
                    pass_a,
                    "-t",
                    f"aquacare/nodes/{mac_a}/heartbeat",
                    "-m",
                    '{"probe":"TC-INFRA-06.01-D"}',
                    "-d",
                ],
                timeout=15,
                secret_values=secret_list,
            )
            paho_d = try_paho_connect(
                "localhost",
                host_port,
                ca_path=None,
                use_tls=False,
                username=mac_a,
                password=pass_a,
                client_id=f"infra-d-{run_suffix}",
                timeout=5.0,
            )
            # Kiểm tra thêm bằng raw TCP gửi trực tiếp khung MQTT CONNECT không mã hóa vào 8883
            raw_plain_probe: dict[str, Any] = {"connected_mqtt": False, "detail": ""}
            try:
                with socket.create_connection(("127.0.0.1", host_port), timeout=5.0) as sock:
                    sock.settimeout(3.0)
                    # MQTT v3.1.1 CONNECT packet (plain text, unencrypted)
                    sock.sendall(b"\x10\x10\x00\x04MQTT\x04\x02\x00\x1e\x00\x04test")
                    resp = sock.recv(64)
                    # TLS alert record starts with 0x15 (Alert) and NEVER MQTT CONNACK (0x20 0x02 ...)
                    is_connack = len(resp) >= 2 and resp[0] == 0x20 and resp[1] == 0x02
                    raw_plain_probe["connected_mqtt"] = is_connack
                    raw_plain_probe["response_hex"] = resp.hex()
                    raw_plain_probe["detail"] = "TLS alert / closed (not MQTT CONNACK)" if not is_connack else "UNEXPECTED CONNACK"
            except Exception as exc:  # noqa: BLE001
                raw_plain_probe["detail"] = f"{type(exc).__name__}: {exc}"

            infra_variants["D_plain_tcp_on_8883"] = {
                "description": "Kết nối không TLS (plain MQTT TCP) vào cổng 8883",
                "expected": "Không kết nối được (listener 8883 từ chối plain TCP bằng TLS alert / wrong version number)",
                "mosquitto_pub": pub_d,
                "paho_check": paho_d,
                "raw_plain_mqtt_probe": raw_plain_probe,
                "passed": pub_d["returncode"] != 0
                and (not paho_d["connected"])
                and (not raw_plain_probe["connected_mqtt"]),
            }

            infra_finished = now_iso()
            infra_duration = round(time.monotonic() - infra_t0, 3)
            infra_passed = all(v["passed"] for v in infra_variants.values())

            infra_report = {
                "test_case_id": "TC-INFRA-06.01",
                "status": "PASSED" if infra_passed else "FAILED",
                "started_at": infra_started,
                "finished_at": infra_finished,
                "duration_seconds": infra_duration,
                "broker_health": health,
                "certificate_metadata": cert_meta["stdout"],
                "variants": infra_variants,
            }
            (infra_dir / "evidence.json").write_text(
                json.dumps(infra_report, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            log_lines = [
                f"=== TC-INFRA-06.01 Execution Log ({infra_started} -> {infra_finished}, {infra_duration}s) ===",
                f"Broker health: {health}",
                "--- Certificate Metadata (Public Only) ---",
                cert_meta["stdout"],
            ]
            for k, v in infra_variants.items():
                log_lines.append(f"\n--- Variant {k}: {'PASSED' if v['passed'] else 'FAILED'} ---")
                log_lines.append(f"Command: {v['mosquitto_pub']['command']}")
                log_lines.append(f"Exit code: {v['mosquitto_pub']['returncode']}")
                if v["mosquitto_pub"]["stdout"]:
                    log_lines.append(f"STDOUT:\n{v['mosquitto_pub']['stdout']}")
                if v["mosquitto_pub"]["stderr"]:
                    log_lines.append(f"STDERR:\n{v['mosquitto_pub']['stderr']}")
                if "paho_check" in v:
                    log_lines.append(f"Paho-MQTT check: {json.dumps(v['paho_check'], ensure_ascii=False)}")
                if "raw_plain_mqtt_probe" in v:
                    log_lines.append(f"Raw plain-TCP MQTT probe: {json.dumps(v['raw_plain_mqtt_probe'], ensure_ascii=False)}")
            (infra_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

            # =====================================================================
            # PHẦN 2: TC-OOP33-BROKER-01 (Tài khoản MAC, ACL, SAN, Tiêu cực TLS/Auth, AsyncAPI)
            # =====================================================================
            broker_started = now_iso()
            broker_t0 = time.monotonic()
            checks: dict[str, Any] = {}

            # 2.1 Chặn anonymous
            anon_res = try_paho_connect(
                "localhost", host_port, ca_path=ca_file, use_tls=True, username=None, password=None, client_id=f"anon-{run_suffix}"
            )
            checks["01_reject_anonymous"] = {
                "expected": "Từ chối kết nối không tài khoản (allow_anonymous false)",
                "actual": anon_res,
                "passed": (not anon_res["connected"]) and (anon_res["rc"] in (4, 5, 134, 135) or anon_res["error"] is not None),
            }

            # 2.2 Chặn sai mật khẩu cho tài khoản MAC
            bad_pass_res = try_paho_connect(
                "localhost",
                host_port,
                ca_path=ca_file,
                use_tls=True,
                username=mac_a,
                password=wrong_pass,
                client_id=f"badpass-{run_suffix}",
            )
            checks["02_reject_wrong_mqtt_password"] = {
                "expected": "Từ chối sai mật khẩu tài khoản MAC 441BF6FDCA24",
                "actual": bad_pass_res,
                "passed": (not bad_pass_res["connected"]) and (bad_pass_res["rc"] in (4, 5, 134, 135)),
            }

            # 2.3 Chặn sai CA (CA giả tự sinh khác chuỗi)
            wrong_ca_res = try_paho_connect(
                "localhost",
                host_port,
                ca_path=wrong_ca_file,
                use_tls=True,
                username=mac_a,
                password=pass_a,
                client_id=f"wrongca-{run_suffix}",
            )
            checks["03_reject_wrong_ca_certificate"] = {
                "expected": "Lỗi xác minh TLS khi dùng CA giả khác chuỗi",
                "actual": wrong_ca_res,
                "passed": (not wrong_ca_res["connected"])
                and ("SSLCertVerificationError" in str(wrong_ca_res["error"]) or "CERTIFICATE_VERIFY_FAILED" in str(wrong_ca_res["error"])),
            }

            # 2.4 Kiểm chứng MQTT_TLS_EXTRA_SAN (đúng SAN DNS pass, ngoài SAN DNS fail)
            san_ok = run_cmd(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    network_name,
                    "--add-host",
                    f"{extra_san_dns}:{broker_ip}",
                    "--entrypoint",
                    "mosquitto_pub",
                    "-v",
                    f"{ca_file}:/tmp/ca.crt:ro",
                    image_tag,
                    "-h",
                    extra_san_dns,
                    "-p",
                    "8883",
                    "--cafile",
                    "/tmp/ca.crt",
                    "-u",
                    mac_a,
                    "-P",
                    pass_a,
                    "-t",
                    f"aquacare/nodes/{mac_a}/heartbeat",
                    "-m",
                    '{"uptimeSec":1,"fwVersion":"esp32-0.1.0","rssi":-50}',
                ],
                timeout=20,
                secret_values=secret_list,
            )
            san_bad = run_cmd(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    network_name,
                    "--add-host",
                    f"outside-san.aquacare.local:{broker_ip}",
                    "--entrypoint",
                    "mosquitto_pub",
                    "-v",
                    f"{ca_file}:/tmp/ca.crt:ro",
                    image_tag,
                    "-h",
                    "outside-san.aquacare.local",
                    "-p",
                    "8883",
                    "--cafile",
                    "/tmp/ca.crt",
                    "-u",
                    mac_a,
                    "-P",
                    pass_a,
                    "-t",
                    f"aquacare/nodes/{mac_a}/heartbeat",
                    "-m",
                    '{"uptimeSec":2,"fwVersion":"esp32-0.1.0","rssi":-50}',
                ],
                timeout=20,
                secret_values=secret_list,
            )
            checks["04_tls_extra_san_verification"] = {
                "expected": f"Chấp nhận DNS trong SAN ({extra_san_dns}) và từ chối DNS ngoài SAN (outside-san.aquacare.local)",
                "san_valid": san_ok,
                "san_invalid": san_bad,
                "passed": san_ok["returncode"] == 0 and san_bad["returncode"] != 0,
            }

            # 2.5 Ma trận ACL theo MAC + đối chiếu AsyncAPI contract
            svc_sub = MqttCollector("localhost", host_port, ca_file, svc_user, svc_pass, f"svc-{run_suffix}")
            node_a = MqttCollector("localhost", host_port, ca_file, mac_a, pass_a, f"esp32-{mac_a}-{run_suffix}")
            node_b = MqttCollector("localhost", host_port, ca_file, mac_b, pass_b, f"esp32-{mac_b}-{run_suffix}")

            try:
                svc_sub.connect(
                    [
                        ("aquacare/nodes/+/telemetry", 1),
                        ("aquacare/nodes/+/heartbeat", 0),
                        ("aquacare/nodes/+/offline-sync", 1),
                        ("aquacare/nodes/+/ack", 1),
                    ]
                )
                # Node A cố subscribe lệnh của chính mình, lệnh của B, và wildcard #
                node_a.connect(
                    [
                        (f"aquacare/nodes/{mac_a}/commands", 1),
                        (f"aquacare/nodes/{mac_b}/commands", 1),
                        ("aquacare/nodes/#", 1),
                    ]
                )
                node_b.connect([(f"aquacare/nodes/{mac_b}/commands", 1)])

                iso_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
                samples_asyncapi = {
                    "MqttTelemetry": {
                        "seq": 1001,
                        "recordedAt": iso_now,
                        "readings": {"PH": 7.21, "TDS": 352.0, "TEMP": 28.1, "LEVEL": 80.5},
                    },
                    "MqttHeartbeat": {
                        "uptimeSec": 120,
                        "fwVersion": "esp32-0.1.0",
                        "rssi": -54,
                    },
                    "MqttOfflineBatch": {
                        "batchId": f"{mac_a}-1001-1",
                        "overflowed": False,
                        "records": [
                            {
                                "seq": 1002,
                                "recordedAt": iso_now,
                                "readings": {"PH": 7.18},
                            }
                        ],
                    },
                    "MqttAck": {
                        "commandId": "cmd-oop68-01",
                        "status": "APPLIED",
                    },
                }
                own_topics = [
                    ("telemetry", "MqttTelemetry", 1),
                    ("heartbeat", "MqttHeartbeat", 0),
                    ("offline-sync", "MqttOfflineBatch", 1),
                    ("ack", "MqttAck", 1),
                ]
                own_results: dict[str, bool] = {}
                for suffix, msg_type, qos in own_topics:
                    topic = f"aquacare/nodes/{mac_a}/{suffix}"
                    body = json.dumps(samples_asyncapi[msg_type])
                    node_a.publish_and_wait(topic, body, qos=qos)
                    got = svc_sub.wait_for_message(topic, body[:24], timeout=3.0)
                    own_results[suffix] = got is not None

                # Service gửi lệnh cho A và B
                cmd_a = json.dumps({"cmd": "RELAY", "commandId": "cmd-for-A-1", "relay": "PUMP", "on": True})
                cmd_b = json.dumps({"cmd": "RELAY", "commandId": "cmd-for-B-1", "relay": "AERATOR", "on": False})
                svc_sub.publish_and_wait(f"aquacare/nodes/{mac_a}/commands", cmd_a, qos=1)
                svc_sub.publish_and_wait(f"aquacare/nodes/{mac_b}/commands", cmd_b, qos=1)

                a_got_own_cmd = node_a.wait_for_message(f"aquacare/nodes/{mac_a}/commands", "cmd-for-A-1", timeout=3.0) is not None
                b_got_own_cmd = node_b.wait_for_message(f"aquacare/nodes/{mac_b}/commands", "cmd-for-B-1", timeout=3.0) is not None

                # Node A cố publish vào 4 topic của B và vào commands của chính mình
                spoof_tag = f"spoof-{run_suffix}"
                for suffix in ("telemetry", "heartbeat", "offline-sync", "ack"):
                    node_a.publish_and_wait(
                        f"aquacare/nodes/{mac_b}/{suffix}",
                        json.dumps({"spoof": spoof_tag, "suffix": suffix}),
                        qos=1,
                    )
                node_a.publish_and_wait(
                    f"aquacare/nodes/{mac_a}/commands",
                    json.dumps({"cmd": "RELAY", "commandId": f"self-{spoof_tag}", "relay": "PUMP", "on": True}),
                    qos=1,
                )

                # Chờ ngắn có kiểm soát (1.2s) xác nhận KHÔNG có bản tin vi phạm nào lọt qua broker
                a_got_b_cmd = node_a.wait_for_message(f"aquacare/nodes/{mac_b}/commands", "cmd-for-B-1", timeout=1.2) is not None
                a_got_self_cmd = node_a.wait_for_message(f"aquacare/nodes/{mac_a}/commands", f"self-{spoof_tag}", timeout=0.6) is not None
                svc_got_spoof_b = any(
                    m["topic"].startswith(f"aquacare/nodes/{mac_b}/") and spoof_tag in m["payload"]
                    for m in svc_sub.messages
                )
                a_leaked_wildcard = any(
                    mac_b in m["topic"] or (m["topic"].endswith("/telemetry")) or (m["topic"].endswith("/heartbeat"))
                    for m in node_a.messages
                )

                contract_check = validate_asyncapi_mqtt_messages(root / "contracts" / "asyncapi.yaml", samples_asyncapi)
                checks["05_acl_mac_isolation_matrix"] = {
                    "expected": "MAC-A chỉ publish 4 topic của mình và chỉ đọc commands của mình; mọi hành vi chéo MAC / tự gửi commands / wildcard bị ACL chặn",
                    "own_publish_delivered": own_results,
                    "a_received_own_command": a_got_own_cmd,
                    "b_received_own_command": b_got_own_cmd,
                    "a_spoof_b_blocked": not svc_got_spoof_b,
                    "a_self_command_blocked": not a_got_self_cmd,
                    "a_read_b_command_blocked": not a_got_b_cmd,
                    "a_wildcard_leak_blocked": not a_leaked_wildcard,
                    "passed": all(own_results.values())
                    and a_got_own_cmd
                    and b_got_own_cmd
                    and (not svc_got_spoof_b)
                    and (not a_got_self_cmd)
                    and (not a_got_b_cmd)
                    and (not a_leaked_wildcard),
                }
                checks["06_asyncapi_mqtt_contract"] = {
                    "expected": "Cả 4 payload MqttTelemetry, MqttHeartbeat, MqttOfflineBatch, MqttAck hợp lệ với contracts/asyncapi.yaml",
                    "details": contract_check,
                    "passed": all(v["valid"] for v in contract_check.values()),
                }
            finally:
                svc_sub.close()
                node_a.close()
                node_b.close()

            # 2.6 Kiểm tra validation MQTT_NODE_ACCOUNTS sai định dạng trong docker-entrypoint.sh
            bad_cases = {
                "lowercase_mac": "441bf6fdca24:pass1234",
                "missing_password": "441BF6FDCA24",
                "short_mac": "441BF6FD:pass1234",
            }
            val_results: dict[str, Any] = {}
            for label, acct_val in bad_cases.items():
                vres = run_cmd(
                    [
                        "docker",
                        "run",
                        "--rm",
                        "-e",
                        f"MQTT_USERNAME={svc_user}",
                        "-e",
                        f"MQTT_PASSWORD={svc_pass}",
                        "-e",
                        f"MQTT_NODE_ACCOUNTS={acct_val}",
                        image_tag,
                    ],
                    timeout=20,
                    secret_values=secret_list + ["pass1234"],
                )
                val_results[label] = {
                    "returncode": vres["returncode"],
                    "stderr": vres["stderr"],
                    "rejected_as_expected": vres["returncode"] != 0 and "MQTT_NODE_ACCOUNTS" in vres["stderr"],
                }
            checks["07_entrypoint_node_accounts_validation"] = {
                "expected": "Từ chối MQTT_NODE_ACCOUNTS sai định dạng MAC 12-hex viết hoa hoặc thiếu mật khẩu (exit != 0)",
                "cases": val_results,
                "passed": all(v["rejected_as_expected"] for v in val_results.values()),
            }

            # Lấy log Mosquitto (đã che bí mật) để đính kèm bằng chứng
            broker_logs = run_cmd(["docker", "logs", broker_name], timeout=20, secret_values=secret_list)

            broker_finished = now_iso()
            broker_duration = round(time.monotonic() - broker_t0, 3)
            broker_passed = all(v["passed"] for v in checks.values())

            broker_report = {
                "test_case_id": "TC-OOP33-BROKER-01",
                "status": "PASSED" if broker_passed else "FAILED",
                "started_at": broker_started,
                "finished_at": broker_finished,
                "duration_seconds": broker_duration,
                "checks": checks,
            }
            (broker_dir / "evidence.json").write_text(
                json.dumps(broker_report, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            (broker_dir / "mosquitto.log").write_text(
                f"=== Mosquitto Broker Log (Sanitized) ===\n{broker_logs['stdout']}\n{broker_logs['stderr']}\n",
                encoding="utf-8",
            )
            summary_lines = [
                f"=== TC-OOP33-BROKER-01 Execution Log ({broker_started} -> {broker_finished}, {broker_duration}s) ===",
            ]
            for k, v in checks.items():
                summary_lines.append(f"- {k}: {'PASSED' if v['passed'] else 'FAILED'} | {v['expected']}")
            (broker_dir / "execution.log").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

            print(f"[TC-INFRA-06.01] {infra_report['status']} ({infra_duration}s)")
            print(f"[TC-OOP33-BROKER-01] {broker_report['status']} ({broker_duration}s)")
            return 0 if (infra_passed and broker_passed) else 1
    finally:
        # Luôn dọn dẹp sạch container, network và image test tạm
        subprocess.run(["docker", "rm", "-f", broker_name], capture_output=True, timeout=30)
        subprocess.run(["docker", "network", "rm", network_name], capture_output=True, timeout=30)
        subprocess.run(["docker", "rmi", "-f", image_tag], capture_output=True, timeout=30)


if __name__ == "__main__":
    sys.exit(main())
