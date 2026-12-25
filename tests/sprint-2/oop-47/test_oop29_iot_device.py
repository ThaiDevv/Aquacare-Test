"""OOP-47 / OOP-29 [S2-07] Automated verification suite for svc-iot-device.

Covers dynamic MAC-to-pond mapping via RabbitMQ, MQTT heartbeat monitoring, Offline detection
via Transactional Outbox, WebSocket device_status snapshots/push, DB role isolation (SW-002),
OpenAPI/AsyncAPI contract compliance, and optional E2E integration with svc-pond-config (OOP-28).

Environment variables:
  AQUACARE_SRC              Root of aquacare-oosd checkout containing PR #34 (default: repo root)
  AQUACARE_POND_CONFIG_SRC  Optional root containing OOP-28 svc-pond-config JAR for TC-OOP29-09
  QA_OFFLINE_TIMEOUT_SEC    HEARTBEAT_OFFLINE_TIMEOUT_SECONDS (default: 90; e.g. 6 for fast CI)
  QA_OFFLINE_CHECK_MS       HEARTBEAT_OFFLINE_CHECK_INTERVAL_MS (default: 5000; e.g. 500 for CI)
  QA_REBOOT_TOLERANCE_SEC   HEARTBEAT_REBOOT_TOLERANCE_SECONDS (default: 5; e.g. 2 for CI)
  JAVA_BIN                  Path to JDK 21 java executable (default: JAVA_HOME/bin/java or 'java')
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt
import pika
import psycopg
from psycopg.rows import dict_row
import websockets

SRC = Path(os.environ.get("AQUACARE_SRC", Path(__file__).resolve().parents[3]))
POND_SRC_ENV = os.environ.get("AQUACARE_POND_CONFIG_SRC", "").strip()
POND_SRC = Path(POND_SRC_ENV) if POND_SRC_ENV else None

OFFLINE_TIMEOUT_SEC = int(os.environ.get("QA_OFFLINE_TIMEOUT_SEC", "90"))
OFFLINE_CHECK_MS = int(os.environ.get("QA_OFFLINE_CHECK_MS", "5000"))
REBOOT_TOLERANCE_SEC = int(os.environ.get("QA_REBOOT_TOLERANCE_SEC", "5"))

PG_IMAGE = "pgvector/pgvector:pg15"
FLYWAY_IMAGE = "flyway/flyway:10"
RMQ_IMAGE = "rabbitmq:3.13-management-alpine"
MQTT_IMAGE = "eclipse-mosquitto:2.0"

TEST_MACS = [
    "A1B2C3D4E5F6",
    "B1B2C3D4E5F6",
    "B2C3D4E5F601",
    "C3D4E5F60102",
    "D4E5F6010203",
    "F60102030405",
    "112233445566",
    "223344556677",
    "334455667788",
    "AABBCCDDEEFF",
    "AABBCCDDEE01",
    "AABBCCDDEE02",
]


def _java_bin() -> str:
    if os.environ.get("JAVA_BIN"):
        return os.environ["JAVA_BIN"]
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidate = Path(java_home) / "bin" / ("java.exe" if os.name == "nt" else "java")
        if candidate.is_file():
            return str(candidate)
    return "java"


def _selinux_enforcing() -> bool:
    try:
        return Path("/sys/fs/selinux/enforce").read_text().strip() == "1"
    except OSError:
        return False


MOUNT_RO = "ro,z" if _selinux_enforcing() else "ro"
MOUNT_RW = "rw,z" if _selinux_enforcing() else "rw"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _iso_utc(ts: dt.datetime | None = None) -> str:
    return (ts or _now_utc()).isoformat().replace("+00:00", "Z")


def _wait_until(fn: Any, timeout: float = 12.0, interval: float = 0.2) -> Any:
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = fn()
        if last:
            return last
        time.sleep(interval)
    return last


def _http_req(
    method: str, url: str, token: str | None = None, body: dict[str, Any] | None = None
) -> tuple[int, Any]:
    headers: dict[str, str] = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, (json.loads(raw) if raw.strip() else None)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            return err.code, (json.loads(raw) if raw.strip() else raw)
        except Exception:
            return err.code, raw
    except (urllib.error.URLError, ConnectionError, OSError) as err:
        return 0, str(err)


class _WsCollector:
    def __init__(self, ws_base: str, pond_id: str, token: str = "qa-ci-token"):
        self.ws_base = ws_base
        self.pond_id = pond_id
        self.token = token
        self.frames: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._ready = threading.Event()
        self._stop = threading.Event()
        self._error: Exception | None = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()
        if not self._ready.wait(timeout=10):
            raise TimeoutError(f"WebSocket connect timeout for pond {self.pond_id}")
        if self._error is not None:
            raise self._error

    def _run(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._main())
        except Exception as ex:
            self._error = ex
            self._ready.set()
        finally:
            loop.close()

    async def _main(self) -> None:
        url = f"{self.ws_base}/ws/v1/ponds/{self.pond_id}/live"
        async with websockets.connect(url, origin="http://localhost:5173", open_timeout=5) as ws:
            await ws.send(json.dumps({"type": "auth", "token": self.token}))
            self._ready.set()
            while not self._stop.is_set():
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=0.2)
                    with self._lock:
                        self.frames.append(json.loads(raw))
                except asyncio.TimeoutError:
                    continue
                except websockets.ConnectionClosed:
                    break

    def snapshot(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self.frames)

    def wait_for_with_index(
        self, predicate: Any, timeout: float = 10.0, start_index: int = 0
    ) -> tuple[int, dict[str, Any]] | None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                for idx in range(start_index, len(self.frames)):
                    frame = self.frames[idx]
                    if predicate(frame):
                        return idx, frame
            time.sleep(0.1)
        return None

    def wait_for(
        self, predicate: Any, timeout: float = 10.0, start_index: int = 0
    ) -> dict[str, Any] | None:
        found = self.wait_for_with_index(predicate, timeout=timeout, start_index=start_index)
        return found[1] if found is not None else None

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=3)


def _mac_event(
    event_type: str,
    pond_id: str,
    colon_mac: str,
    occurred_at: dt.datetime | None = None,
    event_id: str | None = None,
) -> dict[str, Any]:
    eid = event_id or str(uuid.uuid4())
    return {
        "eventId": eid,
        "eventType": event_type,
        "occurredAt": _iso_utc(occurred_at or _now_utc()),
        "correlationId": f"ci-corr-{eid[:8]}",
        "pondId": pond_id,
        "deviceMac": colon_mac,
    }


def _telemetry(seq: int) -> dict[str, Any]:
    return {
        "seq": seq,
        "recordedAt": _iso_utc(),
        "readings": {"PH": 7.4, "TDS": 310.0, "TEMP": 28.2, "LEVEL": 1.25},
    }


IOT_JAR = SRC / "services" / "svc-iot-device" / "target" / "svc-iot-device.jar"
V2_SQL = (
    SRC
    / "services"
    / "svc-iot-device"
    / "src"
    / "main"
    / "resources"
    / "db"
    / "migration"
    / "V2__create_device_runtime_states.sql"
)


@unittest.skipUnless(shutil.which("docker"), "Docker is required")
@unittest.skipUnless(
    IOT_JAR.is_file() and V2_SQL.is_file(),
    f"Built OOP-29 svc-iot-device.jar and V2 migration required under {SRC} (set AQUACARE_SRC)",
)
class Oop29IotDeviceVerificationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.suffix = uuid.uuid4().hex[:8]
        # Ephemeral per-run credentials generated at runtime (no hardcoded secrets in repo)
        cls.admin_pw = f"qa-{secrets.token_hex(8)}"
        cls.iot_db_pw = f"qa-{secrets.token_hex(8)}"
        cls.pond_db_pw = f"qa-{secrets.token_hex(8)}"
        cls.rmq_user = f"qa-rmq-{cls.suffix}"
        cls.rmq_pw = f"qa-{secrets.token_hex(8)}"
        cls.mqtt_svc_pw = f"qa-{secrets.token_hex(8)}"
        cls.mqtt_node_pw = f"qa-{secrets.token_hex(8)}"

        cls.net = f"qa-oop29-net-{cls.suffix}"
        cls.pg_name = f"qa-oop29-pg-{cls.suffix}"
        cls.rmq_name = f"qa-oop29-rmq-{cls.suffix}"
        cls.mqtt_name = f"qa-oop29-mqtt-{cls.suffix}"

        cls.pg_port = _free_port()
        cls.rmq_port = _free_port()
        cls.mqtt_port = _free_port()
        cls.iot_port = _free_port()
        cls.iot_http = f"http://127.0.0.1:{cls.iot_port}"
        cls.iot_ws = f"ws://127.0.0.1:{cls.iot_port}"
        cls.pg_admin_dsn = f"postgresql://postgres:{cls.admin_pw}@127.0.0.1:{cls.pg_port}/postgres"
        cls.pg_svc_dsn = f"postgresql://svc_iot_device:{cls.iot_db_pw}@127.0.0.1:{cls.pg_port}/postgres"

        cls.tmpdir = Path(tempfile.mkdtemp(prefix=f"qa-oop29-{cls.suffix}-"))
        cls.addClassCleanup(shutil.rmtree, cls.tmpdir, True)
        cls.iot_log = cls.tmpdir / "svc-iot-device.log"

        subprocess.run(["docker", "network", "create", cls.net], check=True, capture_output=True)
        cls.addClassCleanup(subprocess.run, ["docker", "network", "rm", cls.net], capture_output=True)

        # 1. Start PostgreSQL 15 + pgvector with db/init
        init_dir = SRC / "db" / "init"
        pg_cmd = [
            "docker", "run", "-d", "--name", cls.pg_name, "--network", cls.net,
            "-p", f"127.0.0.1:{cls.pg_port}:5432",
            "-e", f"POSTGRES_PASSWORD={cls.admin_pw}",
        ]
        role_secrets = {
            "IDENTITY": f"qa-{secrets.token_hex(8)}",
            "POND_CONFIG": cls.pond_db_pw,
            "IOT_DEVICE": cls.iot_db_pw,
            "FEEDING_VISION": f"qa-{secrets.token_hex(8)}",
            "AI_RAG": f"qa-{secrets.token_hex(8)}",
            "COMMERCE_OPS": f"qa-{secrets.token_hex(8)}",
            "NOTIFICATION": f"qa-{secrets.token_hex(8)}",
        }
        for role_suffix, role_secret in role_secrets.items():
            pg_cmd += ["-e", f"DB_PASSWORD_{role_suffix}={role_secret}"]
        pg_cmd += ["-v", f"{init_dir}:/docker-entrypoint-initdb.d:{MOUNT_RO}", PG_IMAGE]
        subprocess.run(pg_cmd, check=True, capture_output=True)
        cls.addClassCleanup(subprocess.run, ["docker", "rm", "-f", "-v", cls.pg_name], capture_output=True)

        # 2. Start RabbitMQ 3.13
        rmq_cmd = [
            "docker", "run", "-d", "--name", cls.rmq_name, "--network", cls.net,
            "--hostname", "qa-rmq",
            "-p", f"127.0.0.1:{cls.rmq_port}:5672",
            "-e", f"RABBITMQ_DEFAULT_USER={cls.rmq_user}",
            "-e", f"RABBITMQ_DEFAULT_PASS={cls.rmq_pw}",
            RMQ_IMAGE,
        ]
        subprocess.run(rmq_cmd, check=True, capture_output=True)
        cls.addClassCleanup(subprocess.run, ["docker", "rm", "-f", "-v", cls.rmq_name], capture_output=True)

        # 3. Configure and start Eclipse Mosquitto 2.0 with deploy/mosquitto/acl
        mqtt_cfg = cls.tmpdir / "mosquitto"
        mqtt_cfg.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC / "deploy" / "mosquitto" / "acl", mqtt_cfg / "acl")
        (mqtt_cfg / "mosquitto.conf").write_text(
            "listener 1883\nallow_anonymous false\npassword_file /mosquitto/config/passwd\n"
            "acl_file /mosquitto/config/acl\npersistence false\nlog_dest stdout\n",
            encoding="ascii",
        )
        mac_list = " ".join(TEST_MACS)
        gen_sh = (
            f"rm -f /mosquitto/config/passwd && touch /mosquitto/config/passwd && "
            f"mosquitto_passwd -b /mosquitto/config/passwd svc-iot-device {cls.mqtt_svc_pw} && "
            f'for m in {mac_list}; do mosquitto_passwd -b /mosquitto/config/passwd "$m" {cls.mqtt_node_pw} || exit 1; done'
        )
        subprocess.run(
            ["docker", "run", "--rm", "-v", f"{mqtt_cfg}:/mosquitto/config:{MOUNT_RW}", MQTT_IMAGE, "sh", "-c", gen_sh],
            check=True,
            capture_output=True,
        )
        mqtt_cmd = [
            "docker", "run", "-d", "--name", cls.mqtt_name, "--network", cls.net,
            "-p", f"127.0.0.1:{cls.mqtt_port}:1883",
            "-v", f"{mqtt_cfg / 'mosquitto.conf'}:/mosquitto/config/mosquitto.conf:{MOUNT_RO}",
            "-v", f"{mqtt_cfg / 'acl'}:/mosquitto/config/acl:{MOUNT_RO}",
            "-v", f"{mqtt_cfg / 'passwd'}:/mosquitto/config/passwd:{MOUNT_RO}",
            MQTT_IMAGE,
        ]
        subprocess.run(mqtt_cmd, check=True, capture_output=True)
        cls.addClassCleanup(subprocess.run, ["docker", "rm", "-f", "-v", cls.mqtt_name], capture_output=True)

        # Wait for PostgreSQL & run Flyway V1/V2
        ok_pg = _wait_until(
            lambda: subprocess.run(
                ["docker", "exec", cls.pg_name, "pg_isready", "-h", "127.0.0.1", "-U", "postgres"],
                capture_output=True,
            ).returncode == 0,
            timeout=90,
            interval=1.0,
        )
        assert ok_pg, "PostgreSQL failed to become ready"

        mig_dir = SRC / "services" / "svc-iot-device" / "src" / "main" / "resources" / "db" / "migration"
        fw = subprocess.run(
            [
                "docker", "run", "--rm", "--network", cls.net,
                "-v", f"{mig_dir}:/flyway/sql:{MOUNT_RO}",
                FLYWAY_IMAGE,
                f"-url=jdbc:postgresql://{cls.pg_name}:5432/postgres",
                "-user=postgres", f"-password={cls.admin_pw}",
                "-defaultSchema=flyway_admin", "-schemas=iot_device_schema",
                "-table=flyway_history_svc_iot_device",
                "migrate",
            ],
            capture_output=True,
            text=True,
        )
        assert fw.returncode == 0, f"Flyway V1/V2 failed:\n{fw.stdout}\n{fw.stderr}"

        # Wait for RabbitMQ
        ok_rmq = _wait_until(
            lambda: subprocess.run(
                ["docker", "exec", cls.rmq_name, "rabbitmq-diagnostics", "-q", "check_port_connectivity"],
                capture_output=True,
            ).returncode == 0,
            timeout=90,
            interval=1.0,
        )
        assert ok_rmq, "RabbitMQ failed to become ready"

        # 4. Launch svc-iot-device.jar with runtime DML-only role svc_iot_device
        env = os.environ.copy()
        env.update(
            {
                "SERVER_PORT": str(cls.iot_port),
                "DB_URL": f"jdbc:postgresql://127.0.0.1:{cls.pg_port}/postgres?currentSchema=iot_device_schema",
                "DB_USERNAME": "svc_iot_device",
                "RABBITMQ_HOST": "127.0.0.1",
                "RABBITMQ_PORT": str(cls.rmq_port),
                "RABBITMQ_USERNAME": cls.rmq_user,
                "RABBITMQ_VHOST": "/",
                "MQTT_URL": f"tcp://127.0.0.1:{cls.mqtt_port}",
                "MQTT_USERNAME": "svc-iot-device",
                "MQTT_CLIENT_ID": f"svc-iot-device-{cls.suffix}",
                "HEARTBEAT_OFFLINE_TIMEOUT_SECONDS": str(OFFLINE_TIMEOUT_SEC),
                "HEARTBEAT_OFFLINE_CHECK_INTERVAL_MS": str(OFFLINE_CHECK_MS),
                "HEARTBEAT_REBOOT_TOLERANCE_SECONDS": str(REBOOT_TOLERANCE_SEC),
                "OUTBOX_EXCHANGE": "aquacare.events",
                "FLYWAY_ENABLED": "false",
            }
        )
        for env_key, env_val in (
            ("DB_PASSWORD_IOT_DEVICE", cls.iot_db_pw),
            ("RABBITMQ_PASSWORD", cls.rmq_pw),
            ("MQTT_PASSWORD", cls.mqtt_svc_pw),
        ):
            env[env_key] = env_val
        cls.iot_proc = subprocess.Popen(
            [_java_bin(), "-jar", str(IOT_JAR), f"--logging.file.name={cls.iot_log.as_posix()}"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        cls.addClassCleanup(cls._stop_proc, cls.iot_proc)

        ok_ready = _wait_until(lambda: _http_req("GET", f"{cls.iot_http}/health/ready")[0] == 200, timeout=45, interval=0.5)
        assert ok_ready, f"svc-iot-device did not become ready on {cls.iot_http}"

    @staticmethod
    def _stop_proc(proc: subprocess.Popen[Any]) -> None:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    # --- Helpers ---
    def pg_query(self, sql: str, params: tuple[Any, ...] = (), dsn: str | None = None) -> list[dict[str, Any]]:
        with psycopg.connect(dsn or self.pg_admin_dsn, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return list(cur.fetchall()) if cur.description else []

    def pg_exec(self, sql: str, params: tuple[Any, ...] = (), dsn: str | None = None) -> None:
        with psycopg.connect(dsn or self.pg_admin_dsn, autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)

    def rmq_conn(self) -> pika.BlockingConnection:
        creds = pika.PlainCredentials(self.rmq_user, self.rmq_pw)
        return pika.BlockingConnection(
            pika.ConnectionParameters(host="127.0.0.1", port=self.rmq_port, virtual_host="/", credentials=creds)
        )

    def rmq_publish(self, routing_key: str, body: bytes | dict[str, Any]) -> None:
        payload = body if isinstance(body, (bytes, bytearray)) else json.dumps(body).encode("utf-8")
        conn = self.rmq_conn()
        try:
            ch = conn.channel()
            ch.confirm_delivery()
            ch.basic_publish(
                exchange="aquacare.events",
                routing_key=routing_key,
                body=payload,
                properties=pika.BasicProperties(content_type="application/json", delivery_mode=2),
            )
        finally:
            conn.close()

    def rmq_bind(self, queue_name: str, routing_key: str, durable: bool = True) -> None:
        conn = self.rmq_conn()
        try:
            ch = conn.channel()
            ch.queue_declare(queue=queue_name, durable=durable, auto_delete=not durable)
            ch.queue_bind(queue=queue_name, exchange="aquacare.events", routing_key=routing_key)
            ch.queue_purge(queue=queue_name)
        finally:
            conn.close()

    def rmq_drain(self, queue_name: str) -> list[dict[str, Any]]:
        msgs: list[dict[str, Any]] = []
        conn = self.rmq_conn()
        try:
            ch = conn.channel()
            for _ in range(100):
                method, props, body = ch.basic_get(queue=queue_name, auto_ack=True)
                if method is None:
                    break
                text = body.decode("utf-8", errors="replace")
                try:
                    parsed: Any = json.loads(text)
                except Exception:
                    parsed = text
                msgs.append({"routing_key": method.routing_key, "body": parsed, "raw": text})
        finally:
            conn.close()
        return msgs

    def rmq_depth(self, queue_name: str) -> int:
        conn = self.rmq_conn()
        try:
            return conn.channel().queue_declare(queue=queue_name, passive=True).method.message_count
        finally:
            conn.close()

    def rmq_delete(self, queue_name: str) -> None:
        try:
            conn = self.rmq_conn()
            try:
                conn.channel().queue_delete(queue=queue_name)
            finally:
                conn.close()
        except Exception:
            pass

    def mqtt_publish(self, mac_compact: str, subtopic: str, payload: bytes | str | dict[str, Any], qos: int = 1) -> None:
        raw = (
            payload
            if isinstance(payload, (bytes, bytearray))
            else (payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload).encode("utf-8"))
        )
        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"ci-{mac_compact}-{uuid.uuid4().hex[:6]}",
            clean_session=True,
        )
        client.username_pw_set(mac_compact, self.mqtt_node_pw)
        connected = threading.Event()
        client.on_connect = lambda *args: connected.set()
        client.connect("127.0.0.1", self.mqtt_port, keepalive=30)
        client.loop_start()
        try:
            self.assertTrue(connected.wait(timeout=5), f"MQTT connect timeout for {mac_compact}")
            info = client.publish(f"aquacare/nodes/{mac_compact}/{subtopic}", raw, qos=qos)
            info.wait_for_publish(timeout=5)
            time.sleep(0.12)
        finally:
            client.loop_stop()
            client.disconnect()

    def log_offset(self) -> int:
        return self.iot_log.stat().st_size if self.iot_log.exists() else 0

    def log_since(self, offset: int) -> list[str]:
        if not self.iot_log.exists():
            return []
        with self.iot_log.open("rb") as f:
            f.seek(offset)
            return [ln for ln in f.read().decode("utf-8", errors="replace").splitlines() if ln.strip()]

    # --- Test Cases ---
    def test_01_dynamic_mac_binding_and_switch(self) -> None:
        """TC-OOP29-01: Dynamic MAC mapping & pond switch without service restart."""
        app_yml = (SRC / "services/svc-iot-device/src/main/resources/application.yml").read_text(encoding="utf-8")
        self.assertNotIn("pond-by-mac", app_yml)

        pid_before = self.iot_proc.pid
        pond_a, pond_b = str(uuid.uuid4()), str(uuid.uuid4())
        mac_colon, mac_compact = "A1:B2:C3:D4:E5:F6", "A1B2C3D4E5F6"

        ws_a = _WsCollector(self.iot_ws, pond_a)
        ws_b = _WsCollector(self.iot_ws, pond_b)
        ws_a.start()
        ws_b.start()
        self.addCleanup(ws_a.close)
        self.addCleanup(ws_b.close)

        self.assertIsNotNone(ws_a.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "UNBOUND"))
        self.assertIsNotNone(ws_b.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "UNBOUND"))

        t1 = _now_utc()
        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_a, mac_colon, t1))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_compact, pond_a),
                )
            )
        )
        self.mqtt_publish(mac_compact, "telemetry", _telemetry(101), qos=1)
        rows1 = _wait_until(
            lambda: (
                r
                if len(
                    r := self.pg_query(
                        "SELECT logical_pond_id FROM iot_device_schema.telemetry_logs WHERE idempotency_key LIKE %s",
                        (f"{mac_compact}:101:%",),
                    )
                )
                == 4
                else None
            )
        )
        self.assertIsNotNone(rows1)
        self.assertTrue(all(str(r["logical_pond_id"]) == pond_a for r in rows1))
        self.assertIsNotNone(ws_a.wait_for(lambda f: f.get("type") == "telemetry" and f.get("seq") == 101))
        time.sleep(0.4)
        self.assertEqual([f for f in ws_b.snapshot() if f.get("type") == "telemetry"], [])

        # Rebind MAC to pond B without restart
        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_b, mac_colon, t1 + dt.timedelta(seconds=5)))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_compact, pond_b),
                )
            )
        )
        self.assertEqual(self.iot_proc.pid, pid_before)
        self.assertTrue(
            _wait_until(
                lambda: len([f for f in ws_a.snapshot() if f.get("type") == "device_status" and f.get("status") == "UNBOUND"]) >= 2
            )
        )
        self.assertIsNotNone(ws_b.wait_for(lambda f: f.get("type") == "device_status" and f.get("deviceMac") == mac_colon))

        self.mqtt_publish(mac_compact, "telemetry", _telemetry(102), qos=1)
        rows2 = _wait_until(
            lambda: (
                r
                if len(
                    r := self.pg_query(
                        "SELECT logical_pond_id FROM iot_device_schema.telemetry_logs WHERE idempotency_key LIKE %s",
                        (f"{mac_compact}:102:%",),
                    )
                )
                == 4
                else None
            )
        )
        self.assertIsNotNone(rows2)
        self.assertTrue(all(str(r["logical_pond_id"]) == pond_b for r in rows2))
        self.assertIsNotNone(ws_b.wait_for(lambda f: f.get("type") == "telemetry" and f.get("seq") == 102))
        time.sleep(0.4)
        self.assertEqual([f["seq"] for f in ws_a.snapshot() if f.get("type") == "telemetry"], [101])

    def test_02a_unbound_mac_drops_telemetry(self) -> None:
        """TC-OOP29-02A: Unbound MAC produces 0 telemetry_logs, 0 TelemetryIngested, 0 WS frames."""
        q_name = f"ci.tc02a.{self.suffix}"
        self.rmq_bind(q_name, "device.telemetry.ingested", durable=False)
        self.addCleanup(self.rmq_delete, q_name)
        mac_compact = "B2C3D4E5F601"
        ws = _WsCollector(self.iot_ws, str(uuid.uuid4()))
        ws.start()
        self.addCleanup(ws.close)

        self.mqtt_publish(mac_compact, "telemetry", _telemetry(201), qos=1)
        time.sleep(1.5)
        cnt = self.pg_query("SELECT count(*) AS c FROM iot_device_schema.telemetry_logs WHERE device_mac=%s", (mac_compact,))[0]["c"]
        self.assertEqual(cnt, 0)
        self.assertEqual(self.rmq_drain(q_name), [])
        self.assertEqual([f for f in ws.snapshot() if f.get("type") == "telemetry"], [])

    def test_02b_mac_unbound_drops_telemetry_and_pushes_unbound(self) -> None:
        """TC-OOP29-02B: MacUnbound sets logical_pond_id=NULL, pushes UNBOUND, drops telemetry."""
        q_name = f"ci.tc02b.{self.suffix}"
        self.rmq_bind(q_name, "device.telemetry.ingested", durable=False)
        self.addCleanup(self.rmq_delete, q_name)
        pond_id = str(uuid.uuid4())
        mac_colon, mac_compact = "C3:D4:E5:F6:01:02", "C3D4E5F60102"

        ws = _WsCollector(self.iot_ws, pond_id)
        ws.start()
        self.addCleanup(ws.close)

        t1 = _now_utc()
        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_id, mac_colon, t1))
        self.assertIsNotNone(ws.wait_for(lambda f: f.get("type") == "device_status" and f.get("deviceMac") == mac_colon))

        self.rmq_publish("pond.mac.unbound", _mac_event("MacUnbound", pond_id, mac_colon, t1 + dt.timedelta(seconds=3)))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id IS NULL",
                    (mac_compact,),
                )
            )
        )
        self.assertTrue(
            _wait_until(
                lambda: len(
                    [
                        f
                        for f in ws.snapshot()
                        if f.get("type") == "device_status"
                        and f.get("status") == "UNBOUND"
                        and f.get("online") is False
                        and f.get("deviceMac") is None
                    ]
                )
                >= 2
            )
        )

        self.mqtt_publish(mac_compact, "telemetry", _telemetry(202), qos=1)
        time.sleep(1.5)
        cnt = self.pg_query("SELECT count(*) AS c FROM iot_device_schema.telemetry_logs WHERE device_mac=%s", (mac_compact,))[0]["c"]
        self.assertEqual(cnt, 0)
        self.assertEqual(self.rmq_drain(q_name), [])
        self.assertEqual([f for f in ws.snapshot() if f.get("type") == "telemetry"], [])

    def test_03_heartbeat_online_and_websocket_snapshots(self) -> None:
        """TC-OOP29-03: MQTT Heartbeat QoS 0 updates DB + WS ONLINE + late/unbound snapshots."""
        pond_id = str(uuid.uuid4())
        pond_empty = str(uuid.uuid4())
        mac_colon, mac_compact = "D4:E5:F6:01:02:03", "D4E5F6010203"

        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_id, mac_colon))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_compact, pond_id),
                )
            )
        )

        ws1 = _WsCollector(self.iot_ws, pond_id)
        ws1.start()
        self.addCleanup(ws1.close)

        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 120, "fwVersion": "fw-1.0.0", "rssi": -62}, qos=0)
        st1 = _wait_until(
            lambda: self.pg_query(
                "SELECT * FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND is_online=TRUE AND current_fw_version='fw-1.0.0'",
                (mac_compact,),
            )
        )
        self.assertIsNotNone(st1)
        f1 = ws1.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "ONLINE" and f.get("fwVersion") == "fw-1.0.0")
        self.assertIsNotNone(f1)
        self.assertEqual(f1["deviceMac"], mac_colon)
        self.assertTrue(f1["online"])

        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 150, "fwVersion": "fw-1.1.0", "rssi": -58}, qos=0)
        st2 = _wait_until(
            lambda: self.pg_query(
                "SELECT * FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND current_fw_version='fw-1.1.0' AND last_uptime_sec=150",
                (mac_compact,),
            )
        )
        self.assertIsNotNone(st2)
        self.assertIsNotNone(ws1.wait_for(lambda f: f.get("type") == "device_status" and f.get("fwVersion") == "fw-1.1.0"))

        ws2 = _WsCollector(self.iot_ws, pond_id)
        ws2.start()
        self.addCleanup(ws2.close)
        self.assertIsNotNone(ws2.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "ONLINE" and f.get("fwVersion") == "fw-1.1.0"))

        ws_empty = _WsCollector(self.iot_ws, pond_empty)
        ws_empty.start()
        self.addCleanup(ws_empty.close)
        self.assertIsNotNone(
            ws_empty.wait_for(
                lambda f: f.get("type") == "device_status"
                and f.get("status") == "UNBOUND"
                and f.get("online") is False
                and f.get("deviceMac") is None
            )
        )

    def test_04_offline_detection_single_event_recovery_and_second_cycle(self) -> None:
        """TC-OOP29-04: Offline after timeout, 1 DeviceOffline event, Online recovery, 2nd offline new eventId."""
        q_name = f"ci.tc04.offline.{self.suffix}"
        self.rmq_bind(q_name, "device.offline", durable=True)
        self.addCleanup(self.rmq_delete, q_name)

        pond_id = str(uuid.uuid4())
        mac_colon, mac_compact = "F6:01:02:03:04:05", "F60102030405"
        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_id, mac_colon))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_compact, pond_id),
                )
            )
        )

        ws = _WsCollector(self.iot_ws, pond_id)
        ws.start()
        self.addCleanup(ws.close)

        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 100, "fwVersion": "fw-off-1.0", "rssi": -60}, qos=0)
        st1 = _wait_until(
            lambda: self.pg_query(
                "SELECT is_online, last_heartbeat_at FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND is_online=TRUE",
                (mac_compact,),
            )
        )
        self.assertIsNotNone(st1)
        t_hb1 = time.monotonic()
        online1 = ws.wait_for_with_index(
            lambda f: f.get("type") == "device_status"
            and f.get("status") == "ONLINE"
            and f.get("deviceMac") == mac_colon
        )
        self.assertIsNotNone(online1, "Expected initial ONLINE WebSocket frame after heartbeat #1")
        online1_idx = online1[0]

        # Pre-timeout check (~60% of timeout)
        time.sleep(max(1.0, OFFLINE_TIMEOUT_SEC * 0.6))
        pre = self.pg_query("SELECT is_online FROM iot_device_schema.device_runtime_states WHERE device_mac=%s", (mac_compact,))[0]
        self.assertTrue(pre["is_online"])
        self.assertEqual(
            self.pg_query("SELECT count(*) AS c FROM iot_device_schema.outbox_events WHERE aggregate_id=%s", (mac_compact,))[0]["c"],
            0,
        )

        # Wait past timeout + at least 3 check intervals
        extra_wait = max(3.0, (OFFLINE_CHECK_MS / 1000.0) * 3.5)
        while time.monotonic() - t_hb1 < OFFLINE_TIMEOUT_SEC + extra_wait:
            time.sleep(0.3)

        st_off1 = self.pg_query("SELECT is_online, offline_notified_at FROM iot_device_schema.device_runtime_states WHERE device_mac=%s", (mac_compact,))[0]
        self.assertFalse(st_off1["is_online"])
        self.assertIsNotNone(st_off1["offline_notified_at"])
        outbox1 = self.pg_query("SELECT id, status, published_at FROM iot_device_schema.outbox_events WHERE aggregate_id=%s", (mac_compact,))
        self.assertEqual(len(outbox1), 1)
        self.assertEqual(outbox1[0]["status"], "PUBLISHED")
        self.assertIsNotNone(outbox1[0]["published_at"])

        msgs1 = [m["body"] for m in self.rmq_drain(q_name) if isinstance(m["body"], dict) and m["body"].get("deviceMac") == mac_colon]
        self.assertEqual(len(msgs1), 1)
        ev1 = msgs1[0]
        uuid.UUID(ev1["eventId"])
        self.assertEqual(ev1["eventType"], "DeviceOffline")
        self.assertEqual(ev1["pondId"], pond_id)
        self.assertTrue(ev1["occurredAt"] and ev1["correlationId"] and ev1["lastHeartbeatAt"])
        offline1 = ws.wait_for_with_index(
            lambda f: f.get("type") == "device_status"
            and f.get("status") == "OFFLINE"
            and f.get("deviceMac") == mac_colon
            and f.get("lastHeartbeatAt") is not None,
            start_index=online1_idx + 1,
        )
        self.assertIsNotNone(offline1, "Expected OFFLINE WebSocket frame strictly after ONLINE frame #1")
        offline1_idx = offline1[0]

        # Recover Online
        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 220, "fwVersion": "fw-off-1.0", "rssi": -59}, qos=0)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND is_online=TRUE AND last_uptime_sec=220",
                    (mac_compact,),
                )
            )
        )
        t_hb2 = time.monotonic()
        online2 = ws.wait_for_with_index(
            lambda f: f.get("type") == "device_status"
            and f.get("status") == "ONLINE"
            and f.get("deviceMac") == mac_colon
            and f.get("uptimeSec") == 220,
            start_index=offline1_idx + 1,
        )
        self.assertIsNotNone(online2, "Expected recovery ONLINE WebSocket frame strictly after OFFLINE frame #1")
        online2_idx = online2[0]

        # Second offline cycle -> 1 new event with distinct eventId + new OFFLINE frame after recovery ONLINE
        while time.monotonic() - t_hb2 < OFFLINE_TIMEOUT_SEC + extra_wait:
            time.sleep(0.3)
        msgs2 = [m["body"] for m in self.rmq_drain(q_name) if isinstance(m["body"], dict) and m["body"].get("deviceMac") == mac_colon]
        self.assertEqual(len(msgs2), 1)
        self.assertNotEqual(msgs2[0]["eventId"], ev1["eventId"])
        offline2 = ws.wait_for_with_index(
            lambda f: f.get("type") == "device_status"
            and f.get("status") == "OFFLINE"
            and f.get("deviceMac") == mac_colon,
            start_index=online2_idx + 1,
        )
        self.assertIsNotNone(offline2, "Expected OFFLINE WebSocket frame #2 strictly after recovery ONLINE frame")

    def test_05_stale_reboot_and_malformed_heartbeats(self) -> None:
        """TC-OOP29-05A/05B/05C: Stale rejection while ONLINE & OFFLINE, reboot recovery, malformed payloads."""
        pond_id = str(uuid.uuid4())
        mac_colon, mac_compact = "11:22:33:44:55:66", "112233445566"
        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_id, mac_colon))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_compact, pond_id),
                )
            )
        )

        # 05A: ONLINE with uptimeSec=300, send duplicate 300 & stale 250 -> ignored, offline on time
        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 300, "fwVersion": "fw-stale-1.0", "rssi": -61}, qos=0)
        st0 = _wait_until(
            lambda: self.pg_query(
                "SELECT last_heartbeat_at FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND last_uptime_sec=300",
                (mac_compact,),
            )
        )
        self.assertIsNotNone(st0)
        hb_valid_at = st0[0]["last_heartbeat_at"]
        t0 = time.monotonic()

        time.sleep(max(1.5, OFFLINE_TIMEOUT_SEC * 0.25))
        off_log = self.log_offset()
        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 300, "fwVersion": "fw-dup", "rssi": -70}, qos=0)
        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 250, "fwVersion": "fw-old", "rssi": -71}, qos=0)
        time.sleep(1.0)

        st_mid = self.pg_query("SELECT last_heartbeat_at, last_uptime_sec FROM iot_device_schema.device_runtime_states WHERE device_mac=%s", (mac_compact,))[0]
        self.assertEqual(st_mid["last_heartbeat_at"], hb_valid_at)
        self.assertEqual(st_mid["last_uptime_sec"], 300)
        self.assertGreaterEqual(len([ln for ln in self.log_since(off_log) if "WARN" in ln and mac_colon in ln]), 2)

        # Wait for scheduled offline (must happen from original hb_valid_at)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND is_online=FALSE",
                    (mac_compact,),
                ),
                timeout=OFFLINE_TIMEOUT_SEC + (OFFLINE_CHECK_MS / 1000.0) * 3 + 5,
            )
        )
        self.assertLess(time.monotonic() - t0, OFFLINE_TIMEOUT_SEC * 1.25 + (OFFLINE_CHECK_MS / 1000.0) * 3)

        # 05B: While OFFLINE at uptime=300, send stale 290 -> 0 flap; send reboot uptime=2 -> ONLINE
        ws = _WsCollector(self.iot_ws, pond_id)
        ws.start()
        self.addCleanup(ws.close)
        self.assertIsNotNone(ws.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "OFFLINE"))

        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 290, "fwVersion": "fw-stale-1.0", "rssi": -61}, qos=0)
        time.sleep(1.5)
        st_290 = self.pg_query("SELECT is_online, last_uptime_sec FROM iot_device_schema.device_runtime_states WHERE device_mac=%s", (mac_compact,))[0]
        self.assertFalse(st_290["is_online"])
        self.assertEqual(st_290["last_uptime_sec"], 300)
        self.assertEqual([f for f in ws.snapshot() if f.get("status") == "ONLINE"], [])

        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 2, "fwVersion": "fw-reboot-1.1", "rssi": -60}, qos=0)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND is_online=TRUE AND last_uptime_sec=2",
                    (mac_compact,),
                )
            )
        )
        self.assertIsNotNone(ws.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "ONLINE"))

        # 05C: Malformed payloads -> WARN logs + 0 DB changes + next valid succeeds
        # Refresh valid heartbeat immediately before 05C so short CI offline timeouts do not expire mid-test
        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 10, "fwVersion": "fw-reboot-1.1", "rssi": -60}, qos=0)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND is_online=TRUE AND last_uptime_sec=10",
                    (mac_compact,),
                )
            )
        )
        before_err = self.pg_query(
            "SELECT last_uptime_sec, current_fw_version, last_rssi, last_heartbeat_at FROM iot_device_schema.device_runtime_states WHERE device_mac=%s",
            (mac_compact,),
        )[0]
        err_log = self.log_offset()
        for bad in (
            b'{"uptimeSec": 10,',
            {"uptimeSec": -1, "fwVersion": "fw-1.0"},
            {"uptimeSec": 10, "rssi": -60},
            {"uptimeSec": 10, "fwVersion": "v" + "a" * 65},
        ):
            self.mqtt_publish(mac_compact, "heartbeat", bad, qos=0)
        time.sleep(1.5)
        after_err = self.pg_query(
            "SELECT last_uptime_sec, current_fw_version, last_rssi, last_heartbeat_at FROM iot_device_schema.device_runtime_states WHERE device_mac=%s",
            (mac_compact,),
        )[0]
        self.assertEqual(after_err, before_err)
        self.assertGreaterEqual(len([ln for ln in self.log_since(err_log) if "WARN" in ln and mac_compact in ln]), 4)

        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 15, "fwVersion": "fw-after-err", "rssi": -58}, qos=0)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND current_fw_version='fw-after-err'",
                    (mac_compact,),
                )
            )
        )

    def test_06_idempotency_out_of_order_and_dlq(self) -> None:
        """TC-OOP29-06A/06B/06C: Idempotent MacBound, out-of-order & mismatched MacUnbound, DLQ routing."""
        # 06A: Duplicate eventId
        pond_a = str(uuid.uuid4())
        mac_a_colon, mac_a_compact = "22:33:44:55:66:77", "223344556677"
        dup_id = str(uuid.uuid4())
        ev = _mac_event("MacBound", pond_a, mac_a_colon, event_id=dup_id)
        for _ in range(5):
            self.rmq_publish("pond.mac.bound", ev)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_a_compact, pond_a),
                )
            )
        )
        time.sleep(1.0)
        self.assertEqual(
            self.pg_query("SELECT count(*) AS c FROM iot_device_schema.processed_events WHERE event_id=%s", (dup_id,))[0]["c"],
            1,
        )

        # 06B: Out-of-order MacUnbound(T+5s) before MacBound(T), and mismatched pondId
        pond_b = str(uuid.uuid4())
        mac_b_colon, mac_b_compact = "33:44:55:66:77:88", "334455667788"
        base_t = _now_utc()
        self.rmq_publish("pond.mac.unbound", _mac_event("MacUnbound", pond_b, mac_b_colon, base_t + dt.timedelta(seconds=5)))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id IS NULL AND binding_updated_at IS NOT NULL",
                    (mac_b_compact,),
                )
            )
        )
        ev_old_bind = _mac_event("MacBound", pond_b, mac_b_colon, base_t)
        self.rmq_publish("pond.mac.bound", ev_old_bind)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query("SELECT 1 FROM iot_device_schema.processed_events WHERE event_id=%s", (ev_old_bind["eventId"],))
            )
        )
        self.assertIsNone(
            self.pg_query("SELECT logical_pond_id FROM iot_device_schema.device_runtime_states WHERE device_mac=%s", (mac_b_compact,))[0][
                "logical_pond_id"
            ]
        )

        ev_wrong = _mac_event("MacUnbound", str(uuid.uuid4()), mac_a_colon, _now_utc() + dt.timedelta(seconds=10))
        self.rmq_publish("pond.mac.unbound", ev_wrong)
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query("SELECT 1 FROM iot_device_schema.processed_events WHERE event_id=%s", (ev_wrong["eventId"],))
            )
        )
        self.assertEqual(
            str(
                self.pg_query("SELECT logical_pond_id FROM iot_device_schema.device_runtime_states WHERE device_mac=%s", (mac_a_compact,))[0][
                    "logical_pond_id"
                ]
            ),
            pond_a,
        )

        # 06C: Malformed events routed to DLQ without infinite requeue
        self.rmq_drain("svc-iot-device.pond.mac.bound.dlq")
        self.rmq_drain("svc-iot-device.pond.mac.unbound.dlq")
        for rk, ev_type in (("pond.mac.bound", "MacBound"), ("pond.mac.unbound", "MacUnbound")):
            self.rmq_publish(rk, b"")
            self.rmq_publish(rk, b"{broken-json")
            self.rmq_publish(rk, {"eventId": str(uuid.uuid4()), "eventType": ev_type})
        self.assertTrue(
            _wait_until(
                lambda: self.rmq_depth("svc-iot-device.pond.mac.bound.dlq") == 3
                and self.rmq_depth("svc-iot-device.pond.mac.unbound.dlq") == 3,
                timeout=30,
                interval=0.5,
            )
        )
        self.assertEqual(self.rmq_depth("svc-iot-device.pond.mac.bound"), 0)
        self.assertEqual(self.rmq_depth("svc-iot-device.pond.mac.unbound"), 0)

        # Subsequent valid event still processed
        pond_ok = str(uuid.uuid4())
        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_ok, mac_b_colon, _now_utc() + dt.timedelta(seconds=20)))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_b_compact, pond_ok),
                )
            )
        )

    def test_07_outbox_recovery_across_rabbitmq_outage(self) -> None:
        """TC-OOP29-07: Outbox retries while RabbitMQ stopped, relays to PUBLISHED upon restart without service restart."""
        q_name = f"ci.tc07.outbox.{self.suffix}"
        self.rmq_bind(q_name, "device.offline", durable=True)
        self.addCleanup(self.rmq_delete, q_name)

        pid_before = self.iot_proc.pid
        pond_id = str(uuid.uuid4())
        mac_colon, mac_compact = "AA:BB:CC:DD:EE:FF", "AABBCCDDEEFF"
        self.rmq_publish("pond.mac.bound", _mac_event("MacBound", pond_id, mac_colon))
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac_compact, pond_id),
                )
            )
        )

        ws = _WsCollector(self.iot_ws, pond_id)
        ws.start()
        self.addCleanup(ws.close)

        self.mqtt_publish(mac_compact, "heartbeat", {"uptimeSec": 50, "fwVersion": "fw-outbox", "rssi": -63}, qos=0)
        online_frame = ws.wait_for_with_index(
            lambda f: f.get("type") == "device_status"
            and f.get("status") == "ONLINE"
            and f.get("deviceMac") == mac_colon
        )
        self.assertIsNotNone(online_frame, "Expected ONLINE WebSocket frame before stopping RabbitMQ")
        online_idx = online_frame[0]

        rmq_stopped = False
        try:
            subprocess.run(["docker", "stop", self.rmq_name], check=True, capture_output=True)
            rmq_stopped = True

            pending1 = _wait_until(
                lambda: (
                    r[0]
                    if (
                        r := self.pg_query(
                            "SELECT id, status, retry_count, last_error FROM iot_device_schema.outbox_events WHERE aggregate_id=%s",
                            (mac_compact,),
                        )
                    )
                    and r[0]["status"] == "PENDING"
                    and r[0]["retry_count"] >= 1
                    and r[0]["last_error"]
                    else None
                ),
                timeout=OFFLINE_TIMEOUT_SEC + 25,
                interval=0.5,
            )
            self.assertIsNotNone(pending1)
            offline_frame = ws.wait_for_with_index(
                lambda f: f.get("type") == "device_status"
                and f.get("status") == "OFFLINE"
                and f.get("deviceMac") == mac_colon,
                start_index=online_idx + 1,
            )
            self.assertIsNotNone(offline_frame, "Expected OFFLINE WebSocket frame strictly after ONLINE frame during outage")
            st_off = self.pg_query("SELECT is_online FROM iot_device_schema.device_runtime_states WHERE device_mac=%s", (mac_compact,))[0]
            self.assertFalse(st_off["is_online"])

            pending2 = _wait_until(
                lambda: (
                    r[0]
                    if (
                        r := self.pg_query(
                            "SELECT retry_count FROM iot_device_schema.outbox_events WHERE id=%s",
                            (pending1["id"],),
                        )
                    )
                    and r[0]["retry_count"] > pending1["retry_count"]
                    else None
                ),
                timeout=20,
                interval=0.5,
            )
            self.assertIsNotNone(pending2)

            subprocess.run(["docker", "start", self.rmq_name], check=True, capture_output=True)
            rmq_stopped = False
            self.assertTrue(
                _wait_until(
                    lambda: subprocess.run(
                        ["docker", "exec", self.rmq_name, "rabbitmq-diagnostics", "-q", "check_port_connectivity"],
                        capture_output=True,
                    ).returncode == 0,
                    timeout=45,
                    interval=1.0,
                )
            )

            published = _wait_until(
                lambda: (
                    r[0]
                    if (
                        r := self.pg_query(
                            "SELECT id, status, published_at FROM iot_device_schema.outbox_events WHERE id=%s",
                            (pending1["id"],),
                        )
                    )
                    and r[0]["status"] == "PUBLISHED"
                    and r[0]["published_at"] is not None
                    else None
                ),
                timeout=65,
                interval=0.5,
            )
            self.assertIsNotNone(published)
            self.assertEqual(self.iot_proc.pid, pid_before)
            msgs = [m["body"] for m in self.rmq_drain(q_name) if isinstance(m["body"], dict) and m["body"].get("deviceMac") == mac_colon]
            self.assertEqual(len(msgs), 1)
            self.assertEqual(msgs[0]["eventId"], str(pending1["id"]))
        finally:
            if rmq_stopped:
                subprocess.run(["docker", "start", self.rmq_name], capture_output=True)
                time.sleep(5)

    def test_08_db_isolation_and_openapi_contract(self) -> None:
        """TC-OOP29-08: Role svc_iot_device DML-only isolation (SW-002) & OpenAPI contract compliance."""
        for tbl in ("device_runtime_states", "processed_events", "outbox_events", "telemetry_logs"):
            fq = f"iot_device_schema.{tbl}"
            p = self.pg_query(
                "SELECT has_table_privilege('svc_iot_device', %s, 'SELECT') s, "
                "has_table_privilege('svc_iot_device', %s, 'INSERT') i, "
                "has_table_privilege('svc_iot_device', %s, 'UPDATE') u, "
                "has_table_privilege('svc_iot_device', %s, 'DELETE') d, "
                "has_table_privilege('svc_iot_device', %s, 'TRUNCATE') t",
                (fq,) * 5,
            )[0]
            self.assertTrue(p["s"] and p["i"] and p["u"] and p["d"])
            self.assertFalse(p["t"])

        for sql in (
            "CREATE TABLE iot_device_schema.qa_forbidden (id INT)",
            "SELECT * FROM flyway_admin.flyway_history_svc_iot_device LIMIT 1",
            "SELECT * FROM pond_config_schema.ponds LIMIT 1",
        ):
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                self.pg_exec(sql, dsn=self.pg_svc_dsn)

        self.assertEqual(_http_req("GET", f"{self.iot_http}/health/live")[0], 200)
        self.assertEqual(_http_req("GET", f"{self.iot_http}/health/ready")[0], 200)
        for non_contract in ("/api/v1/devices/status", "/api/v1/devices/A1:B2:C3:D4:E5:F6/status"):
            self.assertEqual(_http_req("GET", f"{self.iot_http}{non_contract}")[0], 404)

    def test_09_e2e_pond_config_integration(self) -> None:
        """TC-OOP29-09: E2E MacBound/MacUnbound from svc-pond-config (OOP-28) to svc-iot-device (OOP-29)."""
        pond_jar = POND_SRC / "services" / "svc-pond-config" / "target" / "svc-pond-config.jar" if POND_SRC else None
        if not pond_jar or not pond_jar.is_file():
            self.skipTest("AQUACARE_POND_CONFIG_SRC with built svc-pond-config.jar not configured")

        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        import jwt

        mig_dir = POND_SRC / "services" / "svc-pond-config" / "src" / "main" / "resources" / "db" / "migration"
        fw = subprocess.run(
            [
                "docker", "run", "--rm", "--network", self.net,
                "-v", f"{mig_dir}:/flyway/sql:{MOUNT_RO}",
                FLYWAY_IMAGE,
                f"-url=jdbc:postgresql://{self.pg_name}:5432/postgres",
                "-user=postgres", f"-password={self.admin_pw}",
                "-defaultSchema=flyway_admin", "-schemas=pond_config_schema",
                "-table=flyway_history_svc_pond_config",
                "-baselineOnMigrate=true", "-baselineVersion=0",
                "migrate",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(fw.returncode, 0, f"Flyway svc-pond-config failed:\n{fw.stdout}\n{fw.stderr}")

        priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pub_path = self.tmpdir / "tc09_pub.pem"
        pub_path.write_bytes(
            priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        )
        now_s = int(time.time())
        token = jwt.encode(
            {"sub": str(uuid.uuid4()), "role": "CUSTOMER", "token_type": "ACCESS", "iat": now_s, "exp": now_s + 900},
            priv,
            algorithm="RS256",
        )

        pond_port = _free_port()
        pond_http = f"http://127.0.0.1:{pond_port}"
        env = os.environ.copy()
        env.update(
            {
                "SERVER_PORT": str(pond_port),
                "DB_URL": f"jdbc:postgresql://127.0.0.1:{self.pg_port}/postgres?currentSchema=pond_config_schema",
                "DB_USER": "svc_pond_config",
                "RABBITMQ_HOST": "127.0.0.1",
                "RABBITMQ_PORT": str(self.rmq_port),
                "RABBITMQ_USERNAME": self.rmq_user,
                "RABBITMQ_VHOST": "/",
                "JWT_PUBLIC_KEY_LOCATION": pub_path.as_uri(),
                "FLYWAY_ENABLED": "false",
            }
        )
        for env_key, env_val in (
            ("DB_PASSWORD", self.pond_db_pw),
            ("RABBITMQ_PASSWORD", self.rmq_pw),
        ):
            env[env_key] = env_val
        proc = subprocess.Popen([_java_bin(), "-jar", str(pond_jar)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(self._stop_proc, proc)
        self.assertTrue(_wait_until(lambda: _http_req("GET", f"{pond_http}/health/ready")[0] == 200, timeout=35, interval=0.5))

        mac1_colon, mac1_compact = "AA:BB:CC:DD:EE:01", "AABBCCDDEE01"
        mac2_colon = "AA:BB:CC:DD:EE:02"

        code1, p1 = _http_req("POST", f"{pond_http}/api/v1/ponds", token=token, body={"pondName": "CI Pond 1", "pondType": "RAS", "deviceMac": mac1_colon})
        self.assertEqual(code1, 201)
        pond1 = p1["id"]
        self.assertTrue(
            _wait_until(
                lambda: self.pg_query(
                    "SELECT 1 FROM iot_device_schema.device_runtime_states WHERE device_mac=%s AND logical_pond_id=%s",
                    (mac1_compact, pond1),
                )
            )
        )

        ws1 = _WsCollector(self.iot_ws, pond1)
        ws1.start()
        self.addCleanup(ws1.close)
        self.mqtt_publish(mac1_compact, "heartbeat", {"uptimeSec": 900, "fwVersion": "fw-e2e", "rssi": -55}, qos=0)
        self.assertIsNotNone(ws1.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "ONLINE"))
        self.mqtt_publish(mac1_compact, "telemetry", _telemetry(901), qos=1)
        self.assertIsNotNone(ws1.wait_for(lambda f: f.get("type") == "telemetry" and f.get("seq") == 901))

        code2, p2 = _http_req("POST", f"{pond_http}/api/v1/ponds", token=token, body={"pondName": "CI Pond 2", "pondType": "NURSERY", "deviceMac": mac2_colon})
        self.assertEqual(code2, 201)
        pond2 = p2["id"]
        self.assertEqual(_http_req("DELETE", f"{pond_http}/api/v1/ponds/{pond2}/mac", token=token)[0], 204)
        self.assertEqual(_http_req("DELETE", f"{pond_http}/api/v1/ponds/{pond1}/mac", token=token)[0], 204)
        self.assertIsNotNone(ws1.wait_for(lambda f: f.get("type") == "device_status" and f.get("status") == "UNBOUND"))

        ws2 = _WsCollector(self.iot_ws, pond2)
        ws2.start()
        self.addCleanup(ws2.close)
        self.assertEqual(_http_req("PUT", f"{pond_http}/api/v1/ponds/{pond2}/mac", token=token, body={"deviceMac": mac1_colon})[0], 204)
        self.assertIsNotNone(ws2.wait_for(lambda f: f.get("type") == "device_status" and f.get("deviceMac") == mac1_colon and f.get("status") == "ONLINE"))
        self.mqtt_publish(mac1_compact, "telemetry", _telemetry(902), qos=1)
        self.assertIsNotNone(ws2.wait_for(lambda f: f.get("type") == "telemetry" and f.get("seq") == 902))


if __name__ == "__main__":
    unittest.main()
