"""Bộ kiểm thử tích hợp / hợp đồng / bảo mật / hiệu năng cho OOP-63 (OOP-41, Sprint 3).

Xác minh svc-iot-device (lệnh RELAY, SET_MASK, ACK, timeout 3s, Pending Sync offline/restart),
kèm JUnit 5 cho 16 tổ hợp adcMask (TC-POND-06.02). Đọc nguồn từ AQUACARE_SRC / --source
và tuyệt đối không sửa mã sản phẩm.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt
import psycopg
import requests
from websockets.sync.client import connect as ws_connect

from compose_stack import IsolatedStack, StackConfig

VN_TZ = timezone(timedelta(hours=7))
MAC_A_COLON = "A1:B2:C3:D4:E5:F6"
MAC_A_HEX = "A1B2C3D4E5F6"
MAC_3_COLON = "AA:BB:CC:DD:EE:03"
MAC_3_HEX = "AABBCCDDEE03"

# Nơi runner thu thập kết quả chi tiết từng ca để sinh CSV/JSON/REPORT.
CASE_RECORDS: dict[str, dict[str, Any]] = {}
SHARED_CTX: dict[str, Any] = {}


def now_vn_iso() -> str:
    return datetime.now(VN_TZ).isoformat(timespec="milliseconds")


def redact_secrets(text: str) -> str:
    """Che JWT, mật khẩu và giá trị nhạy cảm trước khi lưu log bằng chứng."""
    text = re.sub(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", "<REDACTED_JWT>", text)
    text = re.sub(r"(?i)(Bearer\s+)[^\s\"']+", r"\1<REDACTED_TOKEN>", text)
    text = re.sub(r"(?i)(\"(?:password|accessToken|refreshToken|stepUpToken|token)\"\s*:\s*\")[^\"]+(\")", r"\1<REDACTED>\2", text)
    cfg: StackConfig | None = SHARED_CTX.get("config")
    if cfg:
        for secret in (
            cfg.pg_password,
            cfg.rmq_password,
            cfg.mqtt_svc_password,
            cfg.seed_user_password,
            *cfg.node_passwords.values(),
            SHARED_CTX.get("tk_b_password", ""),
        ):
            if secret:
                text = text.replace(secret, "<REDACTED>")
    return text


def record_case(
    tc_id: str,
    *,
    status: str,
    started_at: str,
    finished_at: str,
    actual: str,
    notes: str = "",
    log_lines: list[str] | None = None,
    metrics: dict[str, Any] | None = None,
) -> None:
    t0 = datetime.fromisoformat(started_at)
    t1 = datetime.fromisoformat(finished_at)
    duration = round(max(0.0, (t1 - t0).total_seconds()), 3)
    log_path: str | None = None
    run_dir: Path | None = SHARED_CTX.get("run_dir")
    if run_dir is not None and log_lines is not None:
        tc_dir = run_dir / tc_id
        tc_dir.mkdir(parents=True, exist_ok=True)
        lp = tc_dir / "01-execution.log"
        lp.write_text(redact_secrets("\n".join(log_lines)) + "\n", encoding="utf-8", newline="\n")
        log_path = lp.relative_to(run_dir).as_posix()
    CASE_RECORDS[tc_id] = {
        "id": tc_id,
        "status": status,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": duration,
        "actual": redact_secrets(actual),
        "notes": redact_secrets(notes),
        "log_rel": log_path,
        "metrics": metrics or {},
    }


class MqttWireTap:
    """Theo dõi lưu lượng MQTT theo đúng ACL Mosquitto (lệnh đọc bằng MAC, ack/telemetry bằng svc-iot-device)."""

    def __init__(self, cfg: StackConfig, mac: str = MAC_A_HEX) -> None:
        self.cfg = cfg
        self.mac = mac
        self.lock = threading.Lock()
        self.events: list[dict[str, Any]] = []
        self._ready_svc = threading.Event()
        self._ready_node = threading.Event()

        self.svc_client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"qa-svc-tap-{uuid.uuid4().hex[:8]}",
            protocol=mqtt.MQTTv5,
        )
        self.svc_client.username_pw_set(cfg.mqtt_svc_user, cfg.mqtt_svc_password)
        self.svc_client.on_connect = self._on_svc_connect
        self.svc_client.on_message = self._on_message

        self.node_client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"qa-node-tap-{uuid.uuid4().hex[:8]}",
            protocol=mqtt.MQTTv5,
        )
        self.node_client.username_pw_set(mac, cfg.node_passwords[mac])
        self.node_client.on_connect = self._on_node_connect
        self.node_client.on_message = self._on_message

    def _on_svc_connect(self, client: mqtt.Client, *_: Any) -> None:
        client.subscribe(f"aquacare/nodes/{self.mac}/ack", qos=1)
        client.subscribe(f"aquacare/nodes/{self.mac}/telemetry", qos=1)
        client.subscribe(f"aquacare/nodes/{self.mac}/heartbeat", qos=0)
        client.subscribe(f"aquacare/nodes/{MAC_3_HEX}/ack", qos=1)
        self._ready_svc.set()

    def _on_node_connect(self, client: mqtt.Client, *_: Any) -> None:
        client.subscribe(f"aquacare/nodes/{self.mac}/commands", qos=1)
        self._ready_node.set()

    def _on_message(self, _client: mqtt.Client, _userdata: Any, msg: mqtt.MQTTMessage) -> None:
        raw = msg.payload.decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"_raw": raw}
        with self.lock:
            self.events.append(
                {
                    "at": now_vn_iso(),
                    "mono": time.monotonic(),
                    "topic": msg.topic,
                    "qos": msg.qos,
                    "payload": parsed,
                }
            )

    def start(self) -> None:
        self.svc_client.connect(self.cfg.mqtt_host, self.cfg.mqtt_port, keepalive=60)
        self.node_client.connect(self.cfg.mqtt_host, self.cfg.mqtt_port, keepalive=60)
        self.svc_client.loop_start()
        self.node_client.loop_start()
        if not (self._ready_svc.wait(10) and self._ready_node.wait(10)):
            raise RuntimeError("MqttWireTap không kết nối kịp tới Mosquitto")
        time.sleep(0.3)

    def publish_ack_as_node(self, payload: dict[str, Any]) -> None:
        info = self.node_client.publish(
            f"aquacare/nodes/{self.mac}/ack",
            json.dumps(payload),
            qos=1,
        )
        info.wait_for_publish(timeout=5)

    def clear(self) -> None:
        with self.lock:
            self.events.clear()

    def mark(self) -> int:
        with self.lock:
            return len(self.events)

    def since(self, idx: int, topic_suffix: str | None = None) -> list[dict[str, Any]]:
        with self.lock:
            items = self.events[idx:]
        if topic_suffix:
            return [e for e in items if e["topic"].endswith(topic_suffix)]
        return list(items)

    def wait_for(self, idx: int, predicate: Any, timeout_s: float = 10.0) -> dict[str, Any] | None:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            for e in self.since(idx):
                if predicate(e):
                    return e
            time.sleep(0.05)
        return None

    def stop(self) -> None:
        for c in (self.svc_client, self.node_client):
            try:
                c.disconnect()
                c.loop_stop()
            except Exception:
                pass


class WsLiveClient:
    """Kết nối WebSocket /ws/v1/ponds/{pondId}/live và lưu lịch sử frame nhận được."""

    def __init__(self, ws_url: str, token: str, origin: str) -> None:
        self.ws_url = ws_url
        self.token = token
        self.origin = origin
        self.lock = threading.Lock()
        self.frames: list[dict[str, Any]] = []
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._err: Exception | None = None
        self._ws = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        try:
            with ws_connect(
                self.ws_url,
                additional_headers={"Origin": self.origin},
                open_timeout=10,
            ) as ws:
                self._ws = ws
                ws.send(json.dumps({"type": "auth", "token": self.token}))
                first = json.loads(ws.recv(timeout=10))
                with self.lock:
                    self.frames.append({"at": now_vn_iso(), "mono": time.monotonic(), "data": first})
                self._ready.set()
                while not self._stop.is_set():
                    try:
                        raw = ws.recv(timeout=0.3)
                    except TimeoutError:
                        continue
                    data = json.loads(raw)
                    with self.lock:
                        self.frames.append({"at": now_vn_iso(), "mono": time.monotonic(), "data": data})
        except Exception as exc:
            self._err = exc
            self._ready.set()

    def start(self) -> None:
        self._thread.start()
        if not self._ready.wait(12) or self._err is not None:
            raise RuntimeError(f"WsLiveClient lỗi kết nối: {self._err}")

    def mark(self) -> int:
        with self.lock:
            return len(self.frames)

    def since(self, idx: int) -> list[dict[str, Any]]:
        with self.lock:
            return list(self.frames[idx:])

    def wait_for(self, idx: int, predicate: Any, timeout_s: float = 10.0) -> dict[str, Any] | None:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            for f in self.since(idx):
                if predicate(f["data"]):
                    return f
            time.sleep(0.03)
        return None

    def latest_status(self) -> dict[str, Any] | None:
        with self.lock:
            for f in reversed(self.frames):
                if f["data"].get("type") == "device_status":
                    return f["data"]
        return None

    def stop(self) -> None:
        self._stop.set()
        if self._ws is not None:
            try:
                self._ws.close()
            except Exception:
                pass
        self._thread.join(timeout=3)


class RabbitMqTap:
    """Bắt sự kiện RabbitMQ qua HTTP Management API bằng queue tạm qa.oop63.events."""

    def __init__(self, cfg: StackConfig, queue_name: str = "qa.oop63.events") -> None:
        self.cfg = cfg
        self.queue_name = queue_name
        self.auth = (cfg.rmq_user, cfg.rmq_password)
        self.base = cfg.rmq_api_url.rstrip("/")

    def setup(self) -> None:
        r = requests.put(
            f"{self.base}/api/queues/%2F/{self.queue_name}",
            auth=self.auth,
            json={"durable": False, "auto_delete": False},
            timeout=10,
        )
        r.raise_for_status()
        r2 = requests.post(
            f"{self.base}/api/bindings/%2F/e/aquacare.events/q/{self.queue_name}",
            auth=self.auth,
            json={"routing_key": "#"},
            timeout=10,
        )
        r2.raise_for_status()

    def drain(self, limit: int = 200) -> list[dict[str, Any]]:
        r = requests.post(
            f"{self.base}/api/queues/%2F/{self.queue_name}/get",
            auth=self.auth,
            json={"count": limit, "ackmode": "ack_requeue_false", "encoding": "auto", "truncate": 50000},
            timeout=10,
        )
        if r.status_code != 200:
            return []
        out = []
        for item in r.json():
            try:
                payload = json.loads(item["payload"])
            except Exception:
                payload = {"_raw": item.get("payload")}
            out.append({"routing_key": item.get("routing_key"), "payload": payload})
        return out

    def wait_for_event(self, event_type: str, predicate: Any = None, timeout_s: float = 12.0) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            collected.extend(self.drain())
            matches = [
                e for e in collected
                if e.get("payload", {}).get("eventType") == event_type
                and (predicate is None or predicate(e["payload"]))
            ]
            if matches:
                return collected
            time.sleep(0.3)
        return collected

    def teardown(self) -> None:
        try:
            requests.delete(f"{self.base}/api/queues/%2F/{self.queue_name}", auth=self.auth, timeout=5)
        except Exception:
            pass


class NodeSimulatorRunner:
    """Chạy bộ giả lập OOP-36 thật từ bản checkout PR #58 trong thư mục tạm tách biệt."""

    def __init__(self, source_dir: Path, cfg: StackConfig, mac: str = MAC_A_HEX) -> None:
        self.cfg = cfg
        self.mac = mac
        self.sim_dir = Path(tempfile.mkdtemp(prefix=f"oop63-sim-{mac}-"))
        shutil.copytree(source_dir / "tools" / "node-simulator", self.sim_dir / "node-simulator")
        self.script = self.sim_dir / "node-simulator" / "simulator.py"
        self.state_file = self.sim_dir / "node-simulator" / ".state" / f"{mac}.json"
        self.proc: subprocess.Popen[str] | None = None
        self.logs: list[str] = []
        self._reader: threading.Thread | None = None

    def start(self, extra_args: list[str] | None = None) -> None:
        self.stop()
        env = os.environ.copy()
        env["MQTT_PASSWORD"] = self.cfg.node_passwords[self.mac]
        env["PYTHONIOENCODING"] = "utf-8"
        cmd = [
            sys.executable,
            str(self.script),
            "--mac",
            self.mac,
            "--host",
            self.cfg.mqtt_host,
            "--port",
            str(self.cfg.mqtt_port),
            "--interval",
            "2",
            "--heartbeat",
            "15",
            *(extra_args or []),
        ]
        self.proc = subprocess.Popen(
            cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self._reader = threading.Thread(target=self._drain_logs, args=(self.proc,), daemon=True)
        self._reader.start()

    def _drain_logs(self, proc: subprocess.Popen[str]) -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            self.logs.append(line.rstrip())
            if len(self.logs) > 400:
                self.logs = self.logs[-400:]

    def read_state(self) -> dict[str, Any]:
        if not self.state_file.exists():
            return {}
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def reset_state_mask_relays(self, mask: int = 15) -> None:
        if self.state_file.exists():
            data = self.read_state()
            data["mask"] = mask
            data["relays"] = {"PUMP": False, "AERATOR": False}
            self.state_file.write_text(json.dumps(data), encoding="utf-8")

    def stop(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=3)
        self.proc = None

    def cleanup(self) -> None:
        self.stop()
        shutil.rmtree(self.sim_dir, ignore_errors=True)


class TestOop63Commands(unittest.TestCase):
    """Toàn bộ 16 ca kiểm thử OOP-63 trên mã PR #58."""

    stack: IsolatedStack | None = None
    owns_stack: bool = False
    cfg: StackConfig
    source_dir: Path
    repo_root: Path
    mqtt_tap: MqttWireTap
    rmq_tap: RabbitMqTap
    sim: NodeSimulatorRunner
    ws: WsLiveClient
    tokens: dict[str, str]
    pond_a_id: str
    pond_c_id: str
    monitor_events: list[dict[str, Any]] = []
    latency_samples: list[dict[str, Any]] = []

    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parents[3]
        src_env = os.environ.get("AQUACARE_SRC")
        if not src_env:
            raise unittest.SkipTest("Thiếu biến môi trường AQUACARE_SRC trỏ tới bản checkout PR #58")
        cls.source_dir = Path(src_env).resolve()

        state_file = os.environ.get("OOP63_STACK_STATE")
        if state_file and Path(state_file).exists():
            cls.cfg = StackConfig.from_json(json.loads(Path(state_file).read_text(encoding="utf-8")))
            cls.owns_stack = False
        else:
            cls.stack = IsolatedStack(cls.source_dir, project_name="aquacare-oop63")
            cls.cfg = cls.stack.prepare(offline_timeout_seconds=int(os.environ.get("OOP63_OFFLINE_TIMEOUT", "90")))
            cls.stack.up()
            cls.owns_stack = True
            keep_state = os.environ.get("OOP63_SAVE_STACK_STATE")
            if keep_state:
                cls.stack.save_state(Path(keep_state))

        SHARED_CTX["config"] = cls.cfg
        cls.tokens = {}
        cls._login_and_seed_ponds()

        cls.rmq_tap = RabbitMqTap(cls.cfg)
        cls.rmq_tap.setup()
        cls.rmq_tap.drain()

        cls.mqtt_tap = MqttWireTap(cls.cfg, MAC_A_HEX)
        cls.mqtt_tap.start()

        cls.sim = NodeSimulatorRunner(cls.source_dir, cls.cfg, MAC_A_HEX)
        cls.sim.start()
        cls._wait_device_online(MAC_A_HEX, timeout_s=30)

        cls.ws = WsLiveClient(
            f"{cls.cfg.ws_base_url}/ws/v1/ponds/{cls.pond_a_id}/live",
            cls.tokens["TK-A"],
            cls.cfg.monitor_origin,
        )
        cls.ws.start()

    @classmethod
    def tearDownClass(cls) -> None:
        for obj_name in ("ws", "sim", "mqtt_tap"):
            obj = getattr(cls, obj_name, None)
            if obj is not None:
                try:
                    obj.cleanup() if obj_name == "sim" else obj.stop()
                except Exception:
                    pass
        if getattr(cls, "rmq_tap", None) is not None:
            cls.rmq_tap.teardown()
        if cls.owns_stack and cls.stack is not None and os.environ.get("OOP63_KEEP_STACK") != "1":
            cls.stack.down(remove_workdir=True)

    @classmethod
    def _db_query(cls, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with psycopg.connect(
            host=cls.cfg.pg_host,
            port=cls.cfg.pg_port,
            user=cls.cfg.pg_user,
            password=cls.cfg.pg_password,
            dbname=cls.cfg.pg_db,
            autocommit=True,
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                if cur.description is None:
                    return []
                cols = [d.name for d in cur.description]
                return [dict(zip(cols, row)) for row in cur.fetchall()]

    @classmethod
    def _login(cls, email: str, password: str) -> str:
        r = requests.post(
            f"{cls.cfg.base_url}/api/v1/auth/login",
            json={"email": email, "password": password},
            timeout=10,
        )
        r.raise_for_status()
        return r.json()["accessToken"]

    @classmethod
    def _login_and_seed_ponds(cls) -> None:
        pw = cls.cfg.seed_user_password
        cls.tokens["TK-A"] = cls._login("customer@aquacare.local", pw)
        cls.tokens["TK-ADMIN"] = cls._login("admin@aquacare.local", pw)
        cls.tokens["TK-MNT"] = cls._login("maintenance@aquacare.local", pw)

        tk_b_email = f"tk-b-{uuid.uuid4().hex[:8]}@aquacare.test"
        tk_b_pw = "Qb" + uuid.uuid4().hex[:10] + "!"
        SHARED_CTX["tk_b_password"] = tk_b_pw
        reg = requests.post(
            f"{cls.cfg.base_url}/api/v1/auth/register",
            json={"email": tk_b_email, "password": tk_b_pw, "fullName": "Customer B QA"},
            timeout=10,
        )
        if reg.status_code not in (200, 201):
            raise RuntimeError(f"Không đăng ký được TK-B: {reg.status_code} {reg.text}")
        cls.tokens["TK-B"] = cls._login(tk_b_email, tk_b_pw)

        hdr_a = {"Authorization": f"Bearer {cls.tokens['TK-A']}"}
        # Tìm AO-A nếu đã tồn tại khi reuse stack
        existing = requests.get(f"{cls.cfg.base_url}/api/v1/ponds", headers=hdr_a, timeout=10).json()
        pond_a = next((p for p in existing if p.get("deviceMac") == MAC_A_COLON), None)
        if pond_a is None:
            r = requests.post(
                f"{cls.cfg.base_url}/api/v1/ponds",
                headers=hdr_a,
                json={"pondName": "AO-A QA OOP-63", "pondType": "RAS", "deviceMac": MAC_A_COLON},
                timeout=10,
            )
            r.raise_for_status()
            pond_a = r.json()
        cls.pond_a_id = pond_a["id"]

        pond_c = next((p for p in existing if p.get("pondName") == "AO-C Unbound OOP-63"), None)
        if pond_c is None:
            r = requests.post(
                f"{cls.cfg.base_url}/api/v1/ponds",
                headers=hdr_a,
                json={"pondName": "AO-C Unbound OOP-63", "pondType": "NURSERY", "deviceMac": MAC_3_COLON},
                timeout=10,
            )
            r.raise_for_status()
            pond_c = r.json()
            ru = requests.delete(f"{cls.cfg.base_url}/api/v1/ponds/{pond_c['id']}/mac", headers=hdr_a, timeout=10)
            ru.raise_for_status()
        cls.pond_c_id = pond_c["id"]

        SHARED_CTX["pond_a_id"] = cls.pond_a_id
        SHARED_CTX["pond_c_id"] = cls.pond_c_id
        # Chờ MacBound tới svc-iot-device
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            rows = cls._db_query(
                "SELECT logical_pond_id FROM iot_device_schema.device_runtime_states WHERE device_mac = %s",
                (MAC_A_HEX,),
            )
            if rows and str(rows[0]["logical_pond_id"]) == cls.pond_a_id:
                break
            time.sleep(0.5)

    @classmethod
    def _wait_device_online(cls, compact_mac: str, timeout_s: float = 35.0) -> None:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            rows = cls._db_query(
                "SELECT is_online FROM iot_device_schema.device_runtime_states WHERE device_mac = %s",
                (compact_mac,),
            )
            if rows and rows[0]["is_online"] is True:
                return
            time.sleep(0.5)
        raise TimeoutError(f"Thiết bị {compact_mac} chưa chuyển ONLINE sau {timeout_s}s")

    @classmethod
    def _wait_device_offline(cls, compact_mac: str, timeout_s: float = 125.0) -> float:
        t0 = time.monotonic()
        deadline = t0 + timeout_s
        while time.monotonic() < deadline:
            rows = cls._db_query(
                "SELECT is_online, offline_notified_at FROM iot_device_schema.device_runtime_states WHERE device_mac = %s",
                (compact_mac,),
            )
            if rows and rows[0]["is_online"] is False:
                return round(time.monotonic() - t0, 2)
            time.sleep(1.0)
        raise TimeoutError(f"Thiết bị {compact_mac} chưa chuyển OFFLINE sau {timeout_s}s")

    @classmethod
    def _post_relay(
        cls,
        relay: str,
        body: Any,
        token: str | None = "TK-A",
        idem_key: str | None = "AUTO",
        raw_body: str | None = None,
    ) -> requests.Response:
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = f"Bearer {cls.tokens[token]}"
        if idem_key == "AUTO":
            headers["Idempotency-Key"] = str(uuid.uuid4())
        elif idem_key is not None:
            headers["Idempotency-Key"] = idem_key
        url = f"{cls.cfg.base_url}/api/v1/ponds/{cls.pond_a_id}/relays/{relay}"
        if raw_body is not None:
            return requests.post(url, headers=headers, data=raw_body, timeout=10)
        return requests.post(url, headers=headers, json=body, timeout=10)

    @classmethod
    def _patch_sensor(cls, pond_id: str, channel: str, body: dict[str, Any], idem_key: str | None = None) -> requests.Response:
        headers = {
            "Authorization": f"Bearer {cls.tokens['TK-A']}",
            "Content-Type": "application/json",
            "Idempotency-Key": idem_key or str(uuid.uuid4()),
        }
        return requests.patch(
            f"{cls.cfg.base_url}/api/v1/ponds/{pond_id}/sensors/{channel}",
            headers=headers,
            json=body,
            timeout=10,
        )

    @classmethod
    def _get_pond(cls, pond_id: str) -> dict[str, Any]:
        r = requests.get(
            f"{cls.cfg.base_url}/api/v1/ponds/{pond_id}",
            headers={"Authorization": f"Bearer {cls.tokens['TK-A']}"},
            timeout=10,
        )
        r.raise_for_status()
        return r.json()

    @classmethod
    def _runtime_row(cls, compact_mac: str = MAC_A_HEX) -> dict[str, Any]:
        rows = cls._db_query(
            "SELECT device_mac, logical_pond_id, active_adc_mask, desired_adc_mask, "
            "mask_sync_status, relay_bitmap, is_online, last_heartbeat_at "
            "FROM iot_device_schema.device_runtime_states WHERE device_mac = %s",
            (compact_mac,),
        )
        return rows[0] if rows else {}

    @classmethod
    def _ensure_all_channels_on_and_relays_off(cls) -> None:
        pond = cls._get_pond(cls.pond_a_id)
        for s in pond["sensors"]:
            if not s["isSamplingEnabled"]:
                payload: dict[str, Any] = {"isSamplingEnabled": True}
                cls._patch_sensor(cls.pond_a_id, s["channel"], payload)
        # Đợi mask sync nếu online
        rt = cls._runtime_row()
        if rt.get("is_online") and rt.get("desired_adc_mask") != 15:
            time.sleep(2)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            rt = cls._runtime_row()
            if rt.get("active_adc_mask") == 15 and rt.get("mask_sync_status") == "SYNCED":
                break
            time.sleep(0.3)
        for relay in ("PUMP", "AERATOR"):
            idx = cls.ws.mark()
            r = cls._post_relay(relay, {"on": False})
            if r.status_code == 202:
                cid = r.json()["commandId"]
                cls.ws.wait_for(idx, lambda d, c=cid: d.get("type") == "command_result" and d.get("commandId") == c and d.get("status") in ("APPLIED", "DUPLICATE", "TIMEOUT"), timeout_s=6)

    @classmethod
    def _push_monitor_snapshot(cls, case_tag: str, ws_status: str = "OPEN") -> None:
        snap_path = SHARED_CTX.get("monitor_state_path")
        if not snap_path:
            return
        summary_cases = [
            {
                "id": k,
                "level": SHARED_CTX.get("plan_map", {}).get(k, {}).get("level", ""),
                "priority": SHARED_CTX.get("plan_map", {}).get(k, {}).get("priority", ""),
                "title": SHARED_CTX.get("plan_map", {}).get(k, {}).get("title", ""),
                "status": v["status"],
                "note": v["actual"][:140],
            }
            for k, v in sorted(CASE_RECORDS.items())
        ]
        payload = {
            "caseTag": case_tag,
            "headerMeta": f"Dữ liệu giả lập AquaCare · PR #58 (13895a7d) · {SHARED_CTX.get('run_id', '')}",
            "wsConn": ws_status,
            "deviceStatus": cls.ws.latest_status() if getattr(cls, "ws", None) else None,
            "events": cls.monitor_events[-25:],
            "latencySamples": cls.latency_samples,
            "summaryCases": summary_cases,
        }
        Path(snap_path).write_text(redact_secrets(json.dumps(payload, ensure_ascii=False, indent=2)), encoding="utf-8")

    # ------------------------------------------------------------------
    # Nhóm 1: Unit test 16 tổ hợp mặt nạ (TC-POND-06.02)
    # ------------------------------------------------------------------
    def test_01_pond_06_02_mask_combinations_unit(self) -> None:
        tc = "TC-POND-06.02"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Chạy JUnit 5 SensorMaskCombinationTest cho 16 tổ hợp kênh"]

        test_java = self.repo_root / "services" / "svc-iot-device" / "src" / "test" / "java" / "com" / "aquacare" / "iotdevice" / "domain" / "SensorMaskCombinationTest.java"
        mvn_work = Path(tempfile.mkdtemp(prefix="oop63-mvn-"))
        try:
            shutil.copytree(self.source_dir / "services", mvn_work / "services")
            dst_test = mvn_work / "services" / "svc-iot-device" / "src" / "test" / "java" / "com" / "aquacare" / "iotdevice" / "domain" / "SensorMaskCombinationTest.java"
            dst_test.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(test_java, dst_test)
            # Bản PR #58 chưa khai báo spring-boot-starter-test trong pom.xml; chỉ chèn vào bản sao tạm để không sửa repo nguồn
            pom_path = mvn_work / "services" / "svc-iot-device" / "pom.xml"
            pom_xml = pom_path.read_text(encoding="utf-8")
            if "spring-boot-starter-test" not in pom_xml:
                dep = (
                    "    <dependency>\n"
                    "      <groupId>org.springframework.boot</groupId>\n"
                    "      <artifactId>spring-boot-starter-test</artifactId>\n"
                    "      <scope>test</scope>\n"
                    "    </dependency>\n"
                    "  </dependencies>"
                )
                pom_path.write_text(pom_xml.replace("  </dependencies>", dep, 1), encoding="utf-8")

            mvn_bin = os.environ.get("MVN_BIN") or shutil.which("mvn")
            if not mvn_bin:
                candidates = list(Path.home().glob(".m2/wrapper/dists/apache-maven-3.9.*/**/bin/mvn.cmd")) + list(Path.home().glob(".m2/wrapper/dists/apache-maven-3.9.*/**/bin/mvn"))
                mvn_bin = str(candidates[0]) if candidates else "mvn"

            env = os.environ.copy()
            current_jh = env.get("JAVA_HOME", "")
            jh_ok = bool(current_jh) and (Path(current_jh) / "bin" / ("java.exe" if os.name == "nt" else "java")).exists() and "21" in current_jh
            if not jh_ok:
                jdks = sorted(list(Path.home().glob(".jdks/ms-21*")) + list(Path.home().glob(".jdks/*21*")))
                if jdks:
                    env["JAVA_HOME"] = str(jdks[0])
                    env["PATH"] = str(jdks[0] / "bin") + os.pathsep + env.get("PATH", "")

            cmd = [
                mvn_bin,
                "-f",
                str(mvn_work / "services" / "pom.xml"),
                "-pl",
                "svc-iot-device",
                "-am",
                "-Dtest=SensorMaskCombinationTest",
                "-Dsurefire.failIfNoSpecifiedTests=false",
                "-DfailIfNoTests=false",
                "-Dcheckstyle.skip=true",
                "test",
            ]
            log_lines.append("CMD: " + " ".join(cmd))
            proc = subprocess.run(cmd, env=env, text=True, capture_output=True)
            output = (proc.stdout or "") + "\n" + (proc.stderr or "")
            log_lines.extend(line for line in output.splitlines() if "TC-POND-06.02" in line or "Tests run:" in line or "BUILD " in line or "ERROR" in line)
            passed_rows = re.findall(r"TC-POND-06\.02 PH=\S+ TDS=\S+ TEMP=\S+ LEVEL=\S+ => fromZero=\d+ fromFull=\d+ expected=\d+", output)
            ok = proc.returncode == 0 and len(passed_rows) == 16
            finished = now_vn_iso()
            actual = f"JUnit 5 exit={proc.returncode}; xác nhận {len(passed_rows)}/16 tổ hợp khớp công thức PH*1+TDS*2+TEMP*4+LEVEL*8 (cả từ 0 và từ 15)."
            record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines, metrics={"combinations": len(passed_rows)})
            self._push_monitor_snapshot(tc)
            self.assertTrue(ok, actual + "\n" + output[-1200:])
        finally:
            shutil.rmtree(mvn_work, ignore_errors=True)

    # ------------------------------------------------------------------
    # Nhóm 2: Online RELAY tests (TC-DEV-01.07, 01.08, 01.01, 01.05, OOP41-01, OOP41-02, 01.03, 01.04)
    # ------------------------------------------------------------------
    def test_02_dev_01_07_invalid_relay_and_body(self) -> None:
        tc = "TC-DEV-01.07"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Kiểm tra từ chối rơ-le và body sai"]
        m_idx = self.mqtt_tap.mark()
        variants = [
            ("A-FEEDER", "FEEDER", {"on": True}, "AUTO", None),
            ("B-LAMP", "LAMP", {"on": True}, "AUTO", None),
            ("C-STR-ON", "PUMP", {"on": "co"}, "AUTO", None),
            ("D-EMPTY-OBJ", "PUMP", {}, "AUTO", None),
            ("E-NO-IDEM-KEY", "PUMP", {"on": True}, None, None),
            ("F-EXTRA-FIELD", "PUMP", {"on": True, "extra": 1}, "AUTO", None),
        ]
        results = []
        all_ok = True
        for label, relay, body, key_mode, raw in variants:
            r = self._post_relay(relay, body, token="TK-A", idem_key=key_mode, raw_body=raw)
            line = f"  {label}: HTTP {r.status_code} body={r.text[:160]}"
            log_lines.append(line)
            results.append(f"{label}={r.status_code}")
            if r.status_code != 422:
                all_ok = False
        time.sleep(0.4)
        cmds = self.mqtt_tap.since(m_idx, "/commands")
        log_lines.append(f"  MQTT commands phát ra: {len(cmds)}")
        ok = all_ok and len(cmds) == 0
        finished = now_vn_iso()
        actual = f"Mã HTTP: {', '.join(results)}; lệnh MQTT RELAY/FEEDER phát ra: {len(cmds)}."
        record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines)
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok, actual)

    def test_03_dev_01_08_relay_rbac_authorization(self) -> None:
        tc = "TC-DEV-01.08"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Kiểm tra phân quyền POST /relays/PUMP"]
        m_idx = self.mqtt_tap.mark()
        cases = [
            ("A-NO-JWT", None, 401),
            ("B-TK-B", "TK-B", 403),
            ("C-TK-ADMIN", "TK-ADMIN", 403),
            ("D-TK-MNT", "TK-MNT", 403),
        ]
        results = []
        all_ok = True
        for label, tok, expected in cases:
            r = self._post_relay("PUMP", {"on": True}, token=tok)
            log_lines.append(f"  {label}: HTTP {r.status_code} (kỳ vọng {expected}) body={r.text[:140]}")
            results.append(f"{label}={r.status_code}")
            if r.status_code != expected:
                all_ok = False
        time.sleep(0.4)
        cmds = self.mqtt_tap.since(m_idx, "/commands")
        log_lines.append(f"  MQTT commands phát ra: {len(cmds)}")
        ok = all_ok and len(cmds) == 0
        finished = now_vn_iso()
        actual = f"Mã HTTP: {', '.join(results)}; lệnh MQTT phát ra: {len(cmds)}."
        record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines)
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok, actual)

    def test_04_dev_01_01_relay_pump_and_aerator_ack_ws(self) -> None:
        tc = "TC-DEV-01.01"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Bật/tắt PUMP và AERATOR, kiểm tra MQTT + ACK + WS"]
        steps_seq = [
            ("PUMP", True, 1),
            ("PUMP", False, 0),
            ("AERATOR", True, 2),
            ("AERATOR", False, 0),
        ]
        seen_cids: set[str] = set()
        details: list[str] = []
        ok = True
        for relay, target_on, expected_bmp in steps_seq:
            m_idx = self.mqtt_tap.mark()
            w_idx = self.ws.mark()
            r = self._post_relay(relay, {"on": target_on})
            if r.status_code != 202:
                ok = False
                details.append(f"{relay}={target_on}:HTTP{r.status_code}")
                continue
            body = r.json()
            cid = body["commandId"]
            if cid in seen_cids:
                ok = False
            seen_cids.add(cid)

            cmd_ev = self.mqtt_tap.wait_for(
                m_idx,
                lambda e, c=cid: e["topic"].endswith("/commands") and e["payload"].get("commandId") == c,
                timeout_s=5,
            )
            ws_ack = self.ws.wait_for(
                w_idx,
                lambda d, c=cid: d.get("type") == "command_result" and d.get("commandId") == c and d.get("status") == "APPLIED",
                timeout_s=5,
            )
            ws_stat = self.ws.wait_for(
                w_idx,
                lambda d, b=expected_bmp: d.get("type") == "device_status" and d.get("relayBitmap") == b,
                timeout_s=5,
            )
            time.sleep(0.15)
            relays_cmds = [e for e in self.mqtt_tap.since(m_idx, "/commands") if e["payload"].get("cmd") == "RELAY"]
            if not (cmd_ev and ws_ack and ws_stat and len(relays_cmds) == 1):
                ok = False
            if ws_ack:
                self.monitor_events.append(ws_ack["data"])
            if cmd_ev:
                p = cmd_ev["payload"]
                if p.get("relay") != relay or p.get("on") is not target_on:
                    ok = False
            sim_state = self.sim.read_state()
            other = "AERATOR" if relay == "PUMP" else "PUMP"
            if sim_state.get("relays", {}).get(relay) is not target_on or sim_state.get("relays", {}).get(other) is not False:
                ok = False
            line = (
                f"  {relay} on={target_on}: HTTP=202 cid={cid} mqttCount={len(relays_cmds)} "
                f"wsAck={bool(ws_ack)} wsStatusBmp={ws_stat['data']['relayBitmap'] if ws_stat else None} "
                f"simRelays={sim_state.get('relays')}"
            )
            log_lines.append(line)
            details.append(f"{relay}={target_on}(202/bmp={expected_bmp})")

        finished = now_vn_iso()
        actual = f"Chuỗi 4 thao tác: {', '.join(details)}; số commandId duy nhất: {len(seen_cids)}/4."
        record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines)
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok, actual)

    def test_05_dev_01_05_idempotency_key_replay(self) -> None:
        tc = "TC-DEV-01.05"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Gửi lặp cùng Idempotency-Key (<100ms) và biến thể đổi payload"]
        key = str(uuid.uuid4())
        m_idx = self.mqtt_tap.mark()
        r1 = self._post_relay("PUMP", {"on": True}, idem_key=key)
        time.sleep(0.03)
        r2 = self._post_relay("PUMP", {"on": True}, idem_key=key)
        time.sleep(0.8)
        r3 = self._post_relay("PUMP", {"on": False}, idem_key=key)
        time.sleep(0.3)
        relay_cmds = [e for e in self.mqtt_tap.since(m_idx, "/commands") if e["payload"].get("cmd") == "RELAY"]
        cid1 = r1.json().get("commandId") if r1.status_code == 202 else None
        cid2 = r2.json().get("commandId") if r2.status_code == 202 else None
        ok = (
            r1.status_code == 202
            and r2.status_code == 202
            and cid1 is not None
            and cid1 == cid2
            and len(relay_cmds) == 1
            and r3.status_code == 409
            and r3.json().get("code") == "IDEMPOTENCY_KEY_REUSED"
        )
        log_lines.append(f"  r1: HTTP {r1.status_code} cid={cid1}")
        log_lines.append(f"  r2: HTTP {r2.status_code} cid={cid2}")
        log_lines.append(f"  r3 (đổi on=false): HTTP {r3.status_code} body={r3.text[:160]}")
        log_lines.append(f"  Tổng lệnh MQTT RELAY: {len(relay_cmds)}")
        # Tắt bơm dọn dẹp
        self._post_relay("PUMP", {"on": False})
        time.sleep(0.4)
        finished = now_vn_iso()
        actual = f"Lần 1={r1.status_code}, Lần 2={r2.status_code}, cùng commandId={cid1 == cid2}, số lệnh MQTT RELAY={len(relay_cmds)}, biến thể C (on=false)={r3.status_code} ({r3.json().get('code')})."
        record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines)
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok, actual)

    def test_06_oop41_01_twenty_command_ack_latency(self) -> None:
        tc = "TC-OOP41-01"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Đo độ trễ gửi lệnh -> ACK (WS APPLIED) 20 lần liên tiếp (<1000 ms)"]
        samples: list[dict[str, Any]] = []
        ok = True
        for i in range(20):
            relay = "PUMP" if (i // 2) % 2 == 0 else "AERATOR"
            desired_on = (i % 2) == 0
            m_idx = self.mqtt_tap.mark()
            w_idx = self.ws.mark()
            t_send = time.monotonic()
            r = self._post_relay(relay, {"on": desired_on})
            if r.status_code != 202:
                ok = False
                log_lines.append(f"  #{i+1:02d}: HTTP {r.status_code}")
                continue
            cid = r.json()["commandId"]
            ws_ev = self.ws.wait_for(
                w_idx,
                lambda d, c=cid: d.get("type") == "command_result" and d.get("commandId") == c and d.get("status") == "APPLIED",
                timeout_s=3.0,
            )
            t_ws_ack = ws_ev["mono"] if ws_ev else None
            http_to_ws_ms = round((t_ws_ack - t_send) * 1000.0, 2) if t_ws_ack else None

            cmd_ev = self.mqtt_tap.wait_for(m_idx, lambda e, c=cid: e["topic"].endswith("/commands") and e["payload"].get("commandId") == c, timeout_s=2)
            ack_ev = self.mqtt_tap.wait_for(m_idx, lambda e, c=cid: e["topic"].endswith("/ack") and e["payload"].get("commandId") == c, timeout_s=2)
            mqtt_rtt_ms = round((ack_ev["mono"] - cmd_ev["mono"]) * 1000.0, 2) if (cmd_ev and ack_ev) else None

            under = http_to_ws_ms is not None and http_to_ws_ms < 1000.0
            if not under:
                ok = False
            row = {
                "seq": i + 1,
                "relay": relay,
                "desired_on": desired_on,
                "command_id": cid,
                "http_to_ws_ack_ms": http_to_ws_ms,
                "mqtt_rtt_ms": mqtt_rtt_ms,
                "under_1000ms": under,
            }
            samples.append(row)
            log_lines.append(
                f"  #{i+1:02d} {relay:<7} on={str(desired_on):<5} http->wsAck={http_to_ws_ms} ms mqttRTT={mqtt_rtt_ms} ms ok={under}"
            )
        TestOop63Commands.latency_samples = samples
        vals = sorted(s["http_to_ws_ack_ms"] for s in samples if s["http_to_ws_ack_ms"] is not None)
        stats = {}
        if vals:
            stats = {
                "n": len(vals),
                "min_ms": vals[0],
                "avg_ms": round(sum(vals) / len(vals), 2),
                "p95_ms": vals[min(len(vals) - 1, max(0, int(len(vals) * 0.95) - 1))],
                "max_ms": vals[-1],
                "under_1000ms": sum(1 for v in vals if v < 1000.0),
            }
        finished = now_vn_iso()
        actual = (
            f"n={stats.get('n', 0)}/20; <1000ms={stats.get('under_1000ms', 0)}/20; "
            f"min={stats.get('min_ms')} ms, avg={stats.get('avg_ms')} ms, p95={stats.get('p95_ms')} ms, max={stats.get('max_ms')} ms."
        )
        log_lines.append("  STATS: " + json.dumps(stats))
        record_case(tc, status="PASSED" if ok and stats.get("under_1000ms") == 20 else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines, metrics=stats)
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok and stats.get("under_1000ms") == 20, actual)

    def test_07_oop41_02_stale_command_id_ack_ignored(self) -> None:
        tc = "TC-OOP41-02"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: ACK mang commandId của lệnh cũ không được đổi trạng thái lệnh mới"]
        # Chuyển simulator sang --no-ack để kiểm soát thủ công thứ tự ACK
        self.sim.start(["--no-ack"])
        time.sleep(2.5)
        try:
            r1 = self._post_relay("PUMP", {"on": True})
            cid1 = r1.json()["commandId"]
            time.sleep(0.08)
            r2 = self._post_relay("PUMP", {"on": False})
            cid2 = r2.json()["commandId"]
            time.sleep(0.3)

            # Xác nhận lệnh 1 đã SUPERSEDED và lệnh 2 đang PENDING
            cmd1_before = self._db_query("SELECT status FROM iot_device_schema.device_commands WHERE command_id = %s", (cid1,))[0]["status"]
            cmd2_before = self._db_query("SELECT status FROM iot_device_schema.device_commands WHERE command_id = %s", (cid2,))[0]["status"]

            # Gửi ACK cho lệnh 2 trước (PUMP=false, bitmap=0)
            w_idx = self.ws.mark()
            self.mqtt_tap.publish_ack_as_node({"commandId": cid2, "status": "APPLIED", "relayBitmap": 0})
            ws_cmd2 = self.ws.wait_for(w_idx, lambda d: d.get("type") == "command_result" and d.get("commandId") == cid2 and d.get("status") == "APPLIED", timeout_s=5)
            # Bây giờ bơm lại ACK của lệnh 1 (cũ) mang relayBitmap=1
            self.mqtt_tap.publish_ack_as_node({"commandId": cid1, "status": "APPLIED", "relayBitmap": 1})
            time.sleep(0.8)

            cmd1_after = self._db_query("SELECT status FROM iot_device_schema.device_commands WHERE command_id = %s", (cid1,))[0]["status"]
            cmd2_after = self._db_query("SELECT status FROM iot_device_schema.device_commands WHERE command_id = %s", (cid2,))[0]["status"]
            rt_after = self._runtime_row()
            ws_cmd1_applied = [f for f in self.ws.since(w_idx) if f["data"].get("type") == "command_result" and f["data"].get("commandId") == cid1 and f["data"].get("status") == "APPLIED"]

            # Thử thêm với SET_MASK (tắt TDS -> 13 rồi bật lại TDS -> 15; bơm lại ACK cũ mask=13)
            m_idx = self.mqtt_tap.mark()
            self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": False})
            mask_cmd1 = self.mqtt_tap.wait_for(m_idx, lambda e: e["topic"].endswith("/commands") and e["payload"].get("cmd") == "SET_MASK" and e["payload"].get("adcMask") == 13, timeout_s=6)
            m_idx2 = self.mqtt_tap.mark()
            self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": True})
            mask_cmd2 = self.mqtt_tap.wait_for(m_idx2, lambda e: e["topic"].endswith("/commands") and e["payload"].get("cmd") == "SET_MASK" and e["payload"].get("adcMask") == 15, timeout_s=6)
            mask_ok = False
            mask_note = "không nhận đủ 2 lệnh SET_MASK"
            if mask_cmd1 and mask_cmd2:
                mc1 = mask_cmd1["payload"]["commandId"]
                mc2 = mask_cmd2["payload"]["commandId"]
                self.mqtt_tap.publish_ack_as_node({"commandId": mc2, "status": "APPLIED", "adcMask": 15})
                time.sleep(0.5)
                self.mqtt_tap.publish_ack_as_node({"commandId": mc1, "status": "APPLIED", "adcMask": 13})
                time.sleep(0.6)
                rt_mask = self._runtime_row()
                mc1_st = self._db_query("SELECT status FROM iot_device_schema.device_commands WHERE command_id = %s", (mc1,))[0]["status"]
                mc2_st = self._db_query("SELECT status FROM iot_device_schema.device_commands WHERE command_id = %s", (mc2,))[0]["status"]
                mask_ok = mc1_st == "SUPERSEDED" and mc2_st == "APPLIED" and rt_mask["active_adc_mask"] == 15 and rt_mask["desired_adc_mask"] == 15
                mask_note = f"SET_MASK old={mc1_st} new={mc2_st} activeMask={rt_mask['active_adc_mask']} desiredMask={rt_mask['desired_adc_mask']}"

            relay_ok = (
                cmd1_before == "SUPERSEDED"
                and cmd2_before == "PENDING"
                and ws_cmd2 is not None
                and cmd1_after == "SUPERSEDED"
                and cmd2_after == "APPLIED"
                and rt_after["relay_bitmap"] == 0
                and len(ws_cmd1_applied) == 0
            )
            ok = relay_ok and mask_ok
            log_lines.extend([
                f"  RELAY cid1={cid1}: {cmd1_before} -> {cmd1_after} (WS APPLIED cũ={len(ws_cmd1_applied)})",
                f"  RELAY cid2={cid2}: {cmd2_before} -> {cmd2_after}, relay_bitmap={rt_after['relay_bitmap']}",
                f"  {mask_note}",
            ])
            finished = now_vn_iso()
            actual = f"RELAY: cmd1={cmd1_after}, cmd2={cmd2_after}, relay_bitmap={rt_after['relay_bitmap']}, WS APPLIED cho cmd1={len(ws_cmd1_applied)}; {mask_note}."
            record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines)
            self._push_monitor_snapshot(tc)
            self.assertTrue(ok, actual)
        finally:
            self.sim.reset_state_mask_relays(15)
            self.sim.start()
            time.sleep(2.5)

    def test_08_dev_01_03_ack_timeout_3_seconds(self) -> None:
        tc = "TC-DEV-01.03"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: GL-NODE --no-ack, kiểm tra API 202 ngay và WS TIMEOUT sau 3–4s"]
        self.sim.reset_state_mask_relays(15)
        self.sim.start(["--no-ack"])
        time.sleep(2.0)
        try:
            w_idx = self.ws.mark()
            t0 = time.monotonic()
            r = self._post_relay("PUMP", {"on": True})
            http_ms = round((time.monotonic() - t0) * 1000.0, 1)
            cid = r.json().get("commandId") if r.status_code == 202 else None
            ws_to = self.ws.wait_for(
                w_idx,
                lambda d, c=cid: d.get("type") == "command_result" and d.get("commandId") == c and d.get("status") == "TIMEOUT",
                timeout_s=6.0,
            )
            timeout_s = round(ws_to["mono"] - t0, 2) if ws_to else None
            if ws_to:
                self.monitor_events.append(ws_to["data"])
            rt = self._runtime_row()
            ok = (
                r.status_code == 202
                and http_ms < 1000.0
                and ws_to is not None
                and timeout_s is not None
                and 2.8 <= timeout_s <= 4.5
                and ws_to["data"].get("detail") == "Thiết bị không phản hồi lệnh"
                and ws_to["data"].get("confirmedOn") is False
                and rt["relay_bitmap"] == 0
            )
            log_lines.append(f"  HTTP={r.status_code} ({http_ms} ms) cid={cid}")
            log_lines.append(f"  WS TIMEOUT sau {timeout_s}s: {json.dumps(ws_to['data'], ensure_ascii=False) if ws_to else None}")
            log_lines.append(f"  DB relay_bitmap={rt['relay_bitmap']}")
            finished = now_vn_iso()
            actual = f"HTTP {r.status_code} ({http_ms} ms, không có 504); WS TIMEOUT sau {timeout_s}s; detail='{ws_to['data'].get('detail') if ws_to else None}'; confirmedOn={ws_to['data'].get('confirmedOn') if ws_to else None}; DB relay_bitmap={rt['relay_bitmap']}."
            record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines, metrics={"http_ms": http_ms, "timeout_s": timeout_s})
            self._push_monitor_snapshot(tc)
            self.assertTrue(ok, actual)
        finally:
            self.sim.reset_state_mask_relays(15)
            self.sim.start()
            time.sleep(2.0)

    def test_09_dev_01_04_late_ack_after_timeout(self) -> None:
        tc = "TC-DEV-01.04"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: GL-NODE --ack-delay 5, chờ 10s kiểm tra đối soát trạng thái thực"]
        self.sim.reset_state_mask_relays(15)
        self.sim.start(["--ack-delay", "5"])
        time.sleep(2.0)
        try:
            m_idx = self.mqtt_tap.mark()
            w_idx = self.ws.mark()
            t0 = time.monotonic()
            r = self._post_relay("PUMP", {"on": True})
            cid = r.json().get("commandId")
            ws_to = self.ws.wait_for(
                w_idx,
                lambda d, c=cid: d.get("type") == "command_result" and d.get("commandId") == c and d.get("status") == "TIMEOUT",
                timeout_s=5.0,
            )
            # Chờ hết 10 giây kể từ lúc gửi để ACK trễ (~5s) kịp tới và kiểm tra không có lệnh thứ 2
            remaining = max(0.0, 10.0 - (time.monotonic() - t0))
            time.sleep(remaining)
            rt = self._runtime_row()
            relay_cmds = [e for e in self.mqtt_tap.since(m_idx, "/commands") if e["payload"].get("cmd") == "RELAY"]
            acks = [e for e in self.mqtt_tap.since(m_idx, "/ack") if e["payload"].get("commandId") == cid]
            ws_reconciled = [
                f["data"] for f in self.ws.since(w_idx)
                if f["data"].get("type") == "device_status" and f["data"].get("relayBitmap") == 1
            ]
            sim_state = self.sim.read_state()
            if ws_to:
                self.monitor_events.append(ws_to["data"])
            ok = (
                r.status_code == 202
                and ws_to is not None
                and len(acks) == 1
                and len(relay_cmds) == 1
                and rt["relay_bitmap"] == 1
                and bool(ws_reconciled)
                and sim_state.get("relays", {}).get("PUMP") is True
            )
            log_lines.extend([
                f"  HTTP={r.status_code} cid={cid}, wsTimeout={ws_to is not None}",
                f"  MQTT RELAY count={len(relay_cmds)}, ACK count={len(acks)}",
                f"  Sau 10s: DB relay_bitmap={rt['relay_bitmap']}, wsReconciled={len(ws_reconciled)}, simRelays={sim_state.get('relays')}",
            ])
            finished = now_vn_iso()
            actual = f"WS báo TIMEOUT lúc ~3s; sau ACK trễ ~5s (chờ tổng 10s): DB relay_bitmap={rt['relay_bitmap']} (PUMP=true khớp GL-NODE), ws device_status cập nhật={len(ws_reconciled)} lần, tổng lệnh MQTT RELAY={len(relay_cmds)}."
            record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines)
            self._push_monitor_snapshot(tc)
            self.assertTrue(ok, actual)
        finally:
            self.sim.start()
            time.sleep(2.0)
            self._post_relay("PUMP", {"on": False})
            time.sleep(0.5)

    # ------------------------------------------------------------------
    # Nhóm 3: Online SET_MASK tests (TC-POND-06.01, 06.05, 06.07)
    # ------------------------------------------------------------------
    def test_10_pond_06_01_disable_tds_single_set_mask(self) -> None:
        tc = "TC-POND-06.01"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Tắt kênh TDS -> kiểm tra SensorMaskChanged, SET_MASK(13), ACK và GET /ponds/{{AO-A}} syncStatus"]
        self._ensure_all_channels_on_and_relays_off()
        self.rmq_tap.drain()
        m_idx = self.mqtt_tap.mark()
        w_idx = self.ws.mark()

        r = self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": False})
        rmq_events = self.rmq_tap.wait_for_event(
            "SensorMaskChanged",
            lambda p: p.get("pondId") == self.pond_a_id and p.get("channel") == "TDS" and p.get("samplingEnabled") is False,
            timeout_s=10,
        )
        mask_changed = [
            e for e in rmq_events
            if e.get("payload", {}).get("eventType") == "SensorMaskChanged"
            and e["payload"].get("channel") == "TDS"
            and e["payload"].get("samplingEnabled") is False
        ]
        cmd_ev = self.mqtt_tap.wait_for(
            m_idx,
            lambda e: e["topic"].endswith("/commands") and e["payload"].get("cmd") == "SET_MASK" and e["payload"].get("adcMask") == 13,
            timeout_s=8,
        )
        cid = cmd_ev["payload"].get("commandId") if cmd_ev else None
        ack_ev = self.mqtt_tap.wait_for(
            m_idx,
            lambda e, c=cid: c is not None and e["topic"].endswith("/ack") and e["payload"].get("commandId") == c and e["payload"].get("status") == "APPLIED",
            timeout_s=6,
        ) if cid else None
        # Chờ event device.sensor-mask.applied xuất qua outbox nếu có
        rmq_applied = self.rmq_tap.wait_for_event(
            "SensorMaskApplied",
            lambda p: p.get("pondId") == self.pond_a_id and p.get("adcMask") == 13,
            timeout_s=5,
        )
        applied_events = [e for e in rmq_applied if e.get("payload", {}).get("eventType") == "SensorMaskApplied" and e["payload"].get("adcMask") == 13]
        time.sleep(0.5)
        all_set_masks = [e for e in self.mqtt_tap.since(m_idx, "/commands") if e["payload"].get("cmd") == "SET_MASK"]
        pond_after = self._get_pond(self.pond_a_id)
        tds_cfg = next(s for s in pond_after["sensors"] if s["channel"] == "TDS")
        rt = self._runtime_row()

        if ws_ev := self.ws.wait_for(w_idx, lambda d, c=cid: c is not None and d.get("type") == "command_result" and d.get("commandId") == c, timeout_s=2):
            self.monitor_events.append(ws_ev["data"])

        api_sync_ok = tds_cfg.get("syncStatus") == "APPLIED"
        core_ok = (
            r.status_code == 200
            and r.json().get("isSamplingEnabled") is False
            and len(mask_changed) == 1
            and len(all_set_masks) == 1
            and bool(cid)
            and ack_ev is not None
            and rt["active_adc_mask"] == 13
            and rt["desired_adc_mask"] == 13
            and rt["mask_sync_status"] == "SYNCED"
        )
        ok = core_ok and api_sync_ok
        log_lines.extend([
            f"  PATCH /sensors/TDS HTTP={r.status_code} body={r.text}",
            f"  RabbitMQ SensorMaskChanged count={len(mask_changed)}, SensorMaskApplied count={len(applied_events)}",
            f"  MQTT SET_MASK count={len(all_set_masks)} commandId={cid} ack={ack_ev['payload'] if ack_ev else None}",
            f"  DB iot_device_schema.device_runtime_states: active={rt['active_adc_mask']} desired={rt['desired_adc_mask']} mask_sync_status={rt['mask_sync_status']}",
            f"  GET /ponds/{{AO-A}} TDS: isSamplingEnabled={tds_cfg['isSamplingEnabled']} syncStatus={tds_cfg['syncStatus']} (kỳ vọng POND.md: APPLIED)",
        ])
        finished = now_vn_iso()
        actual = (
            f"PATCH={r.status_code}; SensorMaskChanged={len(mask_changed)}; SET_MASK(adcMask=13)={len(all_set_masks)} (cid={cid}); "
            f"ACK=APPLIED; DB active={rt['active_adc_mask']} mask_sync_status={rt['mask_sync_status']}; "
            f"SensorMaskApplied phát ra={len(applied_events)}; nhưng GET /ponds/{{AO-A}} TDS.syncStatus='{tds_cfg['syncStatus']}' (chưa chuyển APPLIED)."
        )
        notes = (
            "Lỗi đồng bộ chéo service: svc-iot-device đã phát device.sensor-mask.applied qua Outbox nhưng "
            "svc-pond-config chưa có consumer cập nhật pond_config_schema.sensor_configs.sync_status."
            if not api_sync_ok else ""
        )
        record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, notes=notes, log_lines=log_lines)
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok, actual)

    def test_11_pond_06_05_reenable_tds_resumes_sampling_and_thresholds(self) -> None:
        tc = "TC-POND-06.05"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Bật lại TDS -> kiểm tra SET_MASK(15), telemetry TDS mới và so ngưỡng trở lại"]
        # Đặt ngưỡng TDS 100..400 holdSeconds=0 và chạy giả lập với --tds 500
        self._patch_sensor(self.pond_a_id, "TDS", {"threshold": {"min": 100, "max": 400, "holdSeconds": 0}})
        self.sim.start(["--tds", "500"])
        time.sleep(2.5)
        try:
            self.rmq_tap.drain()
            m_idx = self.mqtt_tap.mark()
            before_count = self._db_query(
                "SELECT COUNT(*) AS n FROM iot_device_schema.telemetry_logs WHERE logical_pond_id = %s AND channel_code = 'TDS'",
                (self.pond_a_id,),
            )[0]["n"]
            r = self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": True})
            cmd_ev = self.mqtt_tap.wait_for(
                m_idx,
                lambda e: e["topic"].endswith("/commands") and e["payload"].get("cmd") == "SET_MASK" and e["payload"].get("adcMask") == 15,
                timeout_s=8,
            )
            ack_ev = self.mqtt_tap.wait_for(
                m_idx,
                lambda e: cmd_ev is not None and e["topic"].endswith("/ack") and e["payload"].get("commandId") == cmd_ev["payload"]["commandId"],
                timeout_s=6,
            ) if cmd_ev else None
            # Chờ >= 2 chu kỳ lấy mẫu (~5s)
            time.sleep(6.0)
            after_count = self._db_query(
                "SELECT COUNT(*) AS n FROM iot_device_schema.telemetry_logs WHERE logical_pond_id = %s AND channel_code = 'TDS'",
                (self.pond_a_id,),
            )[0]["n"]
            proj = self._db_query(
                "SELECT is_sampling_enabled, breach_state FROM iot_device_schema.threshold_projection WHERE logical_pond_id = %s AND channel_code = 'TDS'",
                (self.pond_a_id,),
            )
            breach_events = self.rmq_tap.wait_for_event(
                "ThresholdBreached",
                lambda p: p.get("pondId") == self.pond_a_id and p.get("channel") == "TDS",
                timeout_s=6,
            )
            breaches = [e for e in breach_events if e.get("payload", {}).get("eventType") == "ThresholdBreached" and e["payload"].get("channel") == "TDS"]
            delta = after_count - before_count
            ok = (
                r.status_code == 200
                and cmd_ev is not None
                and ack_ev is not None
                and delta >= 2
                and bool(proj)
                and proj[0]["is_sampling_enabled"] is True
                and len(breaches) >= 1
            )
            log_lines.extend([
                f"  PATCH /sensors/TDS (enable): HTTP={r.status_code}",
                f"  MQTT SET_MASK(15): {cmd_ev['payload'] if cmd_ev else None}, ACK: {ack_ev['payload'] if ack_ev else None}",
                f"  telemetry_logs TDS: before={before_count} after={after_count} delta={delta}",
                f"  threshold_projection TDS: {proj}",
                f"  ThresholdBreached TDS events: {len(breaches)}",
            ])
            finished = now_vn_iso()
            actual = f"SET_MASK(15) gửi và ACK={ack_ev is not None}; telemetry TDS tăng +{delta} dòng sau ACK; threshold_projection={proj[0] if proj else None}; ThresholdBreached TDS={len(breaches)}."
            record_case(tc, status="PASSED" if ok else "FAILED", started_at=started, finished_at=finished, actual=actual, log_lines=log_lines)
            self._push_monitor_snapshot(tc)
            self.assertTrue(ok, actual)
        finally:
            self.sim.start()
            time.sleep(2.5)

    def test_12_pond_06_07_disable_channel_unbound_pond(self) -> None:
        tc = "TC-POND-06.07"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: Tắt kênh TDS khi AO-C chưa gắn bo (kiểm tra POND.md vs openapi.yaml PR #58)"]
        m_idx = self.mqtt_tap.mark()
        r = self._patch_sensor(self.pond_c_id, "TDS", {"isSamplingEnabled": False})
        time.sleep(0.5)
        cmds = self.mqtt_tap.since(m_idx, "/commands")
        log_lines.append(f"  PATCH /ponds/{{AO-C}}/sensors/TDS: HTTP {r.status_code} body={r.text}")
        log_lines.append(f"  MQTT commands phát ra: {len(cmds)}")
        # Ghi nhận rõ sai lệch giữa POND.md v1.0 (200 PENDING_SYNC) và hợp đồng openapi.yaml bản PR #58 (409 NO_BOUND_DEVICE)
        pond_md_match = r.status_code == 200 and r.json().get("syncStatus") == "PENDING_SYNC"
        openapi_match = r.status_code == 409 and r.json().get("code") == "NO_BOUND_DEVICE"
        finished = now_vn_iso()
        actual = (
            f"Thực tế trả HTTP {r.status_code} ({r.text.strip()}), 0 lệnh MQTT. "
            f"Khớp openapi.yaml PR #58 ('409: chưa gắn bo')={openapi_match}, "
            f"nhưng KHÁC đặc tả POND.md v1.0 ('200 PENDING_SYNC rồi tự gửi khi gắn MAC-3')={pond_md_match}."
        )
        notes = "Sai lệch giữa đặc tả POND.md v1.0 và contracts/openapi.yaml + svc-pond-config OOP-37 (409 NO_BOUND_DEVICE). Cần chốt lại yêu cầu ở Sprint 4."
        record_case(tc, status="PASSED" if pond_md_match else "FAILED", started_at=started, finished_at=finished, actual=actual, notes=notes, log_lines=log_lines)
        self._push_monitor_snapshot(tc)
        self.assertTrue(pond_md_match, actual)

    # ------------------------------------------------------------------
    # Nhóm 4: Offline tests (TC-DEV-01.06, TC-POND-07.01, 07.02, 07.04)
    # Dùng timeout mặc định thật của svc-iot-device (90s)
    # ------------------------------------------------------------------
    def test_13_offline_dev_01_06_and_pond_07_01(self) -> None:
        self._ensure_all_channels_on_and_relays_off()
        self.sim.stop()
        wait_sec = self._wait_device_offline(MAC_A_HEX, timeout_s=130)
        self._push_monitor_snapshot("OFFLINE-WAIT")

        # --- TC-DEV-01.06 ---
        tc_dev = "TC-DEV-01.06"
        s0 = now_vn_iso()
        log_dev = [f"[{s0}] {tc_dev}: AO-A đã OFFLINE (sau {wait_sec}s không heartbeat). Gửi lệnh bật bơm."]
        m_idx_dev = self.mqtt_tap.mark()
        t0 = time.monotonic()
        r_off = self._post_relay("PUMP", {"on": True})
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
        time.sleep(0.5)
        relay_cmds_off = [e for e in self.mqtt_tap.since(m_idx_dev, "/commands") if e["payload"].get("cmd") == "RELAY"]
        log_dev.append(f"  HTTP {r_off.status_code} ({elapsed_ms} ms) body={r_off.text}")
        log_dev.append(f"  MQTT RELAY cmds while offline: {len(relay_cmds_off)}")

        # --- TC-POND-07.01 ---
        tc_p71 = "TC-POND-07.01"
        s71 = now_vn_iso()
        log_71 = [f"[{s71}] {tc_p71}: AO-A đang OFFLINE (sau {wait_sec}s). Tắt TDS rồi bật lại GL-NODE."]
        m_idx_71 = self.mqtt_tap.mark()
        r_dis = self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": False})
        time.sleep(5.0)
        masks_while_off = [e for e in self.mqtt_tap.since(m_idx_71, "/commands") if e["payload"].get("cmd") == "SET_MASK"]
        rt_mid = self._runtime_row()
        log_71.append(f"  PATCH /sensors/TDS offline: HTTP {r_dis.status_code} body={r_dis.text}")
        log_71.append(f"  Sau 5s offline: SET_MASK count={len(masks_while_off)}, DB desired={rt_mid['desired_adc_mask']} sync={rt_mid['mask_sync_status']}")

        # Chờ đúng 5 phút (300 giây) trước khi bật lại GL-NODE theo đặc tả TC-DEV-01.06 trong DEV.md
        wait_reconnect_s = float(os.environ.get("OOP63_OFFLINE_RELAY_WAIT_SECONDS", "300"))
        log_dev.append(f"  Chờ {wait_reconnect_s:.0f}s trước khi bật lại GL-NODE (kiểm tra không tồn lệnh RELAY cũ)...")
        t_wait = time.monotonic()
        while (elapsed := time.monotonic() - t_wait) < wait_reconnect_s:
            time.sleep(min(30.0, wait_reconnect_s - elapsed))
        waited_s = round(time.monotonic() - t_wait, 1)

        # Kết nối lại GL-NODE để kiểm chứng cả 01.06 (không nhận RELAY cũ) và 07.01 (tự gửi SET_MASK 13)
        m_idx_rec = self.mqtt_tap.mark()
        self.sim.start()
        self._wait_device_online(MAC_A_HEX, timeout_s=30)
        mask_cmd = self.mqtt_tap.wait_for(
            m_idx_rec,
            lambda e: e["topic"].endswith("/commands") and e["payload"].get("cmd") == "SET_MASK" and e["payload"].get("adcMask") == 13,
            timeout_s=60,
        )
        time.sleep(15.0)
        stale_relays = [e for e in self.mqtt_tap.since(m_idx_rec, "/commands") if e["payload"].get("cmd") == "RELAY"]
        all_masks_rec = [e for e in self.mqtt_tap.since(m_idx_rec, "/commands") if e["payload"].get("cmd") == "SET_MASK"]
        rt_after = self._runtime_row()
        sim_after = self.sim.read_state()
        pond_after = self._get_pond(self.pond_a_id)
        tds_after = next(s for s in pond_after["sensors"] if s["channel"] == "TDS")

        # Kết luận TC-DEV-01.06
        ok_dev = (
            r_off.status_code == 409
            and r_off.json().get("code") == "DEVICE_OFFLINE"
            and elapsed_ms < 2000.0
            and waited_s >= 300.0
            and len(relay_cmds_off) == 0
            and len(stale_relays) == 0
            and sim_after.get("relays", {}).get("PUMP") is False
        )
        log_dev.append(f"  Sau {waited_s}s offline và reconnect GL-NODE (+15s): stale MQTT RELAY={len(stale_relays)}, simRelays={sim_after.get('relays')}")
        f_dev = now_vn_iso()
        record_case(
            tc_dev,
            status="PASSED" if ok_dev else "FAILED",
            started_at=s0,
            finished_at=f_dev,
            actual=f"Offline sau {wait_sec}s: POST /relays/PUMP trả ngay HTTP {r_off.status_code} ({r_off.json().get('code')}) trong {elapsed_ms} ms; chờ {waited_s}s rồi bật lại GL-NODE (+15s), 0 lệnh RELAY lúc offline và {len(stale_relays)} lệnh cũ khi nối lại; PUMP={sim_after.get('relays', {}).get('PUMP')}.",
            notes="",
            log_lines=log_dev,
        )

        # Kết luận TC-POND-07.01
        api_sync_ok = tds_after.get("syncStatus") == "APPLIED"
        core_71 = (
            r_dis.status_code == 200
            and r_dis.json().get("syncStatus") == "PENDING_SYNC"
            and len(masks_while_off) == 0
            and rt_mid["mask_sync_status"] == "PENDING_SYNC"
            and len(all_masks_rec) == 1
            and mask_cmd is not None
            and rt_after["active_adc_mask"] == 13
            and rt_after["mask_sync_status"] == "SYNCED"
            and sim_after.get("mask") == 13
        )
        ok_71 = core_71 and api_sync_ok
        log_71.append(f"  Sau reconnect: SET_MASK count={len(all_masks_rec)}, DB active={rt_after['active_adc_mask']} sync={rt_after['mask_sync_status']}, simMask={sim_after.get('mask')}")
        log_71.append(f"  GET /ponds/{{AO-A}} TDS syncStatus={tds_after['syncStatus']} (kỳ vọng POND.md: APPLIED)")
        f_71 = now_vn_iso()
        record_case(
            tc_p71,
            status="PASSED" if ok_71 else "FAILED",
            started_at=s71,
            finished_at=f_71,
            actual=f"Offline PATCH=200 (PENDING_SYNC), 0 lệnh khi offline; nối lại tự gửi {len(all_masks_rec)} lệnh SET_MASK(13), DB active=13 mask_sync_status={rt_after['mask_sync_status']}, simMask={sim_after.get('mask')}; nhưng GET /ponds/{{AO-A}} TDS.syncStatus='{tds_after['syncStatus']}'.",
            notes="Cùng nguyên nhân với TC-POND-06.01: svc-pond-config chưa consume device.sensor-mask.applied." if not api_sync_ok else "",
            log_lines=log_71,
        )
        self._push_monitor_snapshot(tc_p71)
        with self.subTest(tc=tc_dev):
            self.assertTrue(ok_dev, f"{tc_dev} không đạt (waited={waited_s}s, stale={len(stale_relays)})")
        with self.subTest(tc=tc_p71):
            self.assertTrue(ok_71, f"{tc_p71} không đạt (GET /ponds TDS.syncStatus='{tds_after['syncStatus']}')")

    def test_14_offline_pond_07_02_multiple_changes_final_state(self) -> None:
        self._ensure_all_channels_on_and_relays_off()
        self.sim.stop()
        wait_sec = self._wait_device_offline(MAC_A_HEX, timeout_s=130)

        tc = "TC-POND-07.02"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: AO-A OFFLINE ({wait_sec}s), gửi 3 PATCH: tắt TDS -> bật TDS -> tắt LEVEL"]
        r1 = self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": False})
        time.sleep(0.3)
        r2 = self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": True})
        time.sleep(0.3)
        r3 = self._patch_sensor(self.pond_a_id, "LEVEL", {"isSamplingEnabled": False})
        time.sleep(1.5)
        rt_mid = self._runtime_row()
        log_lines.append(f"  3 PATCH HTTP: {r1.status_code}, {r2.status_code}, {r3.status_code}; DB desired={rt_mid['desired_adc_mask']} sync={rt_mid['mask_sync_status']}")

        m_idx = self.mqtt_tap.mark()
        self.sim.start()
        self._wait_device_online(MAC_A_HEX, timeout_s=30)
        cmd = self.mqtt_tap.wait_for(
            m_idx,
            lambda e: e["topic"].endswith("/commands") and e["payload"].get("cmd") == "SET_MASK" and e["payload"].get("adcMask") == 7,
            timeout_s=60,
        )
        time.sleep(3.0)
        rt_after = self._runtime_row()
        sim_after = self.sim.read_state()
        pond_after = self._get_pond(self.pond_a_id)
        tds_cfg = next(s for s in pond_after["sensors"] if s["channel"] == "TDS")
        lvl_cfg = next(s for s in pond_after["sensors"] if s["channel"] == "LEVEL")
        all_masks = [e["payload"].get("adcMask") for e in self.mqtt_tap.since(m_idx, "/commands") if e["payload"].get("cmd") == "SET_MASK"]
        api_sync_ok = tds_cfg["syncStatus"] == "APPLIED" and lvl_cfg["syncStatus"] == "APPLIED"
        core_ok = (
            r1.status_code == r2.status_code == r3.status_code == 200
            and cmd is not None
            and rt_after["active_adc_mask"] == 7
            and rt_after["desired_adc_mask"] == 7
            and rt_after["mask_sync_status"] == "SYNCED"
            and sim_after.get("mask") == 7
            and tds_cfg["isSamplingEnabled"] is True
            and lvl_cfg["isSamplingEnabled"] is False
        )
        ok = core_ok and api_sync_ok
        log_lines.extend([
            f"  SET_MASK gửi khi online lại: {all_masks}",
            f"  DB active={rt_after['active_adc_mask']} desired={rt_after['desired_adc_mask']} sync={rt_after['mask_sync_status']}, simMask={sim_after.get('mask')}",
            f"  GET /ponds: TDS(en={tds_cfg['isSamplingEnabled']}, sync={tds_cfg['syncStatus']}), LEVEL(en={lvl_cfg['isSamplingEnabled']}, sync={lvl_cfg['syncStatus']})",
        ])
        finished = now_vn_iso()
        record_case(
            tc,
            status="PASSED" if ok else "FAILED",
            started_at=started,
            finished_at=finished,
            actual=f"SET_MASK sau reconnect={all_masks}; mặt nạ cuối GL-NODE={sim_after.get('mask')}, DB active={rt_after['active_adc_mask']} mask_sync_status={rt_after['mask_sync_status']}; GET /ponds TDS={tds_cfg['syncStatus']} LEVEL={lvl_cfg['syncStatus']}.",
            notes="Cùng nguyên nhân với TC-POND-06.01: svc-pond-config chưa consume device.sensor-mask.applied." if not api_sync_ok else "",
            log_lines=log_lines,
        )
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok, f"{tc} không đạt (GET /ponds TDS={tds_cfg['syncStatus']} LEVEL={lvl_cfg['syncStatus']})")

    def test_15_offline_pond_07_04_service_restart_pending_mask(self) -> None:
        if self.stack is None:
            self.skipTest("Không sở hữu đối tượng IsolatedStack để restart")
        self._ensure_all_channels_on_and_relays_off()
        self.sim.stop()
        wait_sec = self._wait_device_offline(MAC_A_HEX, timeout_s=130)

        tc = "TC-POND-07.04"
        started = now_vn_iso()
        log_lines = [f"[{started}] {tc}: AO-A OFFLINE ({wait_sec}s), tắt TDS rồi restart svc-iot-device & svc-pond-config"]
        r = self._patch_sensor(self.pond_a_id, "TDS", {"isSamplingEnabled": False})
        time.sleep(1.5)
        rt_before = self._runtime_row()
        log_lines.append(f"  Trước restart: HTTP={r.status_code}, DB desired={rt_before['desired_adc_mask']} sync={rt_before['mask_sync_status']}")

        self.stack.restart("svc-iot-device", "svc-pond-config")
        log_lines.append("  Đã restart svc-iot-device và svc-pond-config -> healthy")
        # Khởi động lại WsLiveClient và MqttWireTap sau khi service restart
        self.ws.stop()
        self.ws = WsLiveClient(
            f"{self.cfg.ws_base_url}/ws/v1/ponds/{self.pond_a_id}/live",
            self.tokens["TK-A"],
            self.cfg.monitor_origin,
        )
        self.ws.start()

        m_idx = self.mqtt_tap.mark()
        self.sim.start()
        self._wait_device_online(MAC_A_HEX, timeout_s=30)
        cmd = self.mqtt_tap.wait_for(
            m_idx,
            lambda e: e["topic"].endswith("/commands") and e["payload"].get("cmd") == "SET_MASK" and e["payload"].get("adcMask") == 13,
            timeout_s=60,
        )
        time.sleep(3.0)
        rt_after = self._runtime_row()
        sim_after = self.sim.read_state()
        pond_after = self._get_pond(self.pond_a_id)
        tds_cfg = next(s for s in pond_after["sensors"] if s["channel"] == "TDS")
        api_sync_ok = tds_cfg["syncStatus"] == "APPLIED"
        core_ok = (
            r.status_code == 200
            and cmd is not None
            and rt_after["active_adc_mask"] == 13
            and rt_after["mask_sync_status"] == "SYNCED"
            and sim_after.get("mask") == 13
        )
        ok = core_ok and api_sync_ok
        log_lines.append(f"  Sau restart & reconnect: cmd={cmd['payload'] if cmd else None}, DB active={rt_after['active_adc_mask']} sync={rt_after['mask_sync_status']}, simMask={sim_after.get('mask')}")
        log_lines.append(f"  GET /ponds TDS syncStatus={tds_cfg['syncStatus']} (kỳ vọng POND.md: APPLIED)")
        finished = now_vn_iso()
        record_case(
            tc,
            status="PASSED" if ok else "FAILED",
            started_at=started,
            finished_at=finished,
            actual=f"Sau restart svc-iot-device + svc-pond-config và nối lại GL-NODE: tự gửi SET_MASK(13)={cmd is not None}, DB active={rt_after['active_adc_mask']} mask_sync_status={rt_after['mask_sync_status']}, simMask={sim_after.get('mask')}; nhưng GET /ponds TDS.syncStatus='{tds_cfg['syncStatus']}'.",
            notes="Cùng nguyên nhân với TC-POND-06.01: svc-pond-config chưa consume device.sensor-mask.applied." if not api_sync_ok else "",
            log_lines=log_lines,
        )
        self._ensure_all_channels_on_and_relays_off()
        self._push_monitor_snapshot(tc)
        self.assertTrue(ok, f"{tc} không đạt (GET /ponds TDS.syncStatus='{tds_cfg['syncStatus']}')")
