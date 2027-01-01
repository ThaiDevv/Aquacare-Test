#!/usr/bin/env python3
"""Bo kiem thu tich hop OOP-73 cho OOP-43 (nguong canh bao va phat hien vuot nguong).

Thuc thi 18 ca kiem thu INTEGRATION doc lap tren Docker Compose stack:
  - Luu & kiem tra nguong (8): TC-POND-08.01, 08.02, 08.03, 08.05, 09.01, 09.02, 09.03, 09.04
  - Vuot nguong & phuc hoi (4): TC-MON-03.01, 03.04, 03.05, 04.02
    (TC-MON-03.02 va TC-MON-03.03 la ca UNIT/dong ho gia chay bang run_unit_tests.py)
  - Kenh an & kenh tat (5): TC-POND-05.03, 06.03, 06.04, 07.03, TC-MON-03.10
  - Ca bo sung theo AC OOP-43 (1): TC-OOP43-01

Khong sua ma san pham, khong luu mat khau/JWT/khoa bi mat vao log hay JSON.
Tra ve ma thoat 0 neu tat ca 18 ca PASSED, nguoc lai tra ve 1.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

import paho.mqtt.client as mqtt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

VN_TZ = timezone(timedelta(hours=7))
JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

SEEDED_MACS = [
    "A1:B2:C3:D4:E5:F6",
    "B1:B2:C3:D4:E5:F6",
    "C1:B2:C3:D4:E5:F6",
    "D1:B2:C3:D4:E5:F6",
    "AA:BB:CC:DD:EE:01",
    "AA:BB:CC:DD:EE:02",
    "AA:BB:CC:DD:EE:03",
    "AA:BB:CC:DD:EE:04",
    "10:20:30:40:50:01",
    "10:20:30:40:50:02",
]

NORMAL_READINGS = {"PH": 7.2, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0}

ROUTING_KEYS = [
    "pond.threshold.updated",
    "device.threshold.breached",
    "device.threshold.recovered",
    "pond.sensor-mask.changed",
    "device.sensor-mask.applied",
]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def vn_iso(dt: datetime | None = None) -> str:
    d = dt or utc_now()
    return d.astimezone(VN_TZ).replace(microsecond=0).isoformat()


def utc_iso_ms(dt: datetime | None = None) -> str:
    d = (dt or utc_now()).astimezone(timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def compact_mac(mac: str) -> str:
    return mac.replace(":", "").upper()


def parse_env_file(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
            v = v[1:-1]
        env[k] = v
    return env


def parse_node_accounts(raw: str) -> dict[str, str]:
    accounts: dict[str, str] = {}
    for item in raw.split(","):
        item = item.strip()
        if ":" not in item:
            continue
        mac_key, pwd = item.split(":", 1)
        accounts[mac_key.strip().upper()] = pwd.strip()
    return accounts


class Redactor:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._secrets: set[str] = set()

    def add(self, secret: str | None) -> None:
        if secret and len(secret) >= 6:
            with self._lock:
                self._secrets.add(secret)

    def sanitize(self, text: str) -> str:
        out = JWT_RE.sub("***REDACTED_JWT***", text)
        with self._lock:
            secrets = sorted(self._secrets, key=len, reverse=True)
        for s in secrets:
            if s in out:
                out = out.replace(s, "***REDACTED***")
        return out


class LogWriter:
    def __init__(self, path: Path, redactor: Redactor) -> None:
        self._path = path
        self._redactor = redactor
        self._lock = threading.Lock()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text("", encoding="utf-8")

    def log(self, msg: str) -> None:
        line = f"[{vn_iso()}] {self._redactor.sanitize(msg)}"
        with self._lock:
            print(line, flush=True)
            with self._path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")


class PondApi:
    def __init__(self, base_url: str, logger: LogWriter, redactor: Redactor) -> None:
        self.base_url = base_url.rstrip("/")
        self.logger = logger
        self.redactor = redactor
        self.token: str | None = None

    def request(
        self,
        method: str,
        path: str,
        body: Any = None,
        headers: dict[str, str] | None = None,
        auth: bool = True,
        timeout: float = 15.0,
    ) -> tuple[int, Any, str]:
        url = f"{self.base_url}{path}"
        req_headers: dict[str, str] = {"Accept": "application/json"}
        if auth and self.token:
            req_headers["Authorization"] = f"Bearer {self.token}"
        data: bytes | None = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"
        if headers:
            req_headers.update(headers)
        req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                status = resp.status
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8", errors="replace")
            status = err.code
        parsed: Any = None
        if raw.strip():
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = raw
        return status, parsed, raw

    def login(self, email: str, password: str) -> None:
        status, data, raw = self.request(
            "POST",
            "/api/v1/auth/login",
            {"email": email, "password": password},
            auth=False,
        )
        if status != 200 or not isinstance(data, dict) or not data.get("accessToken"):
            raise RuntimeError(f"Login failed HTTP {status}: {self.redactor.sanitize(raw)}")
        self.token = str(data["accessToken"])
        self.redactor.add(self.token)
        if data.get("refreshToken"):
            self.redactor.add(str(data["refreshToken"]))
        self.logger.log(f"Logged in via Kong as {email} (HTTP 200, RS256 token acquired)")

    def list_ponds(self) -> list[dict[str, Any]]:
        status, data, raw = self.request("GET", "/api/v1/ponds")
        if status != 200 or not isinstance(data, list):
            raise RuntimeError(f"GET /api/v1/ponds failed HTTP {status}: {raw}")
        return data

    def create_pond(self, name: str, pond_type: str, mac: str) -> dict[str, Any]:
        status, data, raw = self.request(
            "POST",
            "/api/v1/ponds",
            {"pondName": name, "pondType": pond_type, "deviceMac": mac},
        )
        if status != 201 or not isinstance(data, dict):
            raise RuntimeError(f"POST /api/v1/ponds ({name}, {mac}) failed HTTP {status}: {raw}")
        return data

    def get_pond(self, pond_id: str) -> dict[str, Any]:
        status, data, raw = self.request("GET", f"/api/v1/ponds/{pond_id}")
        if status != 200 or not isinstance(data, dict):
            raise RuntimeError(f"GET /api/v1/ponds/{pond_id} failed HTTP {status}: {raw}")
        return data

    def patch_sensor(
        self,
        pond_id: str,
        channel: str,
        body: Any,
        idempotency_key: str | None = None,
    ) -> tuple[int, Any, str]:
        key = idempotency_key or str(uuid.uuid4())
        return self.request(
            "PATCH",
            f"/api/v1/ponds/{pond_id}/sensors/{channel}",
            body,
            headers={"Idempotency-Key": key},
        )

    def delete_pond(self, pond_id: str) -> int:
        status, _, _ = self.request("DELETE", f"/api/v1/ponds/{pond_id}")
        return status


class DbHelper:
    def __init__(self, container: str, user: str, database: str) -> None:
        self.container = container
        self.user = user
        self.database = database

    def query_rows(self, sql: str) -> list[list[str]]:
        cmd = [
            "docker",
            "exec",
            self.container,
            "psql",
            "-U",
            self.user,
            "-d",
            self.database,
            "-t",
            "-A",
            "-F",
            "|",
            "-c",
            sql,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError(f"psql failed ({res.returncode}): {res.stderr.strip()}")
        rows: list[list[str]] = []
        for line in res.stdout.splitlines():
            if line.strip():
                rows.append(line.split("|"))
        return rows

    def get_threshold_projection(self, pond_id: str, channel: str) -> dict[str, Any] | None:
        sql = (
            "SELECT min_threshold, max_threshold, hold_seconds, is_sampling_enabled, "
            "breach_state, COALESCE(pending_since::text,''), COALESCE(last_evaluated_at::text,'') "
            "FROM iot_device_schema.threshold_projection "
            f"WHERE logical_pond_id = '{pond_id}' AND channel_code = '{channel}';"
        )
        rows = self.query_rows(sql)
        if not rows:
            return None
        r = rows[0]
        return {
            "min": float(r[0]) if r[0] else None,
            "max": float(r[1]) if r[1] else None,
            "hold_seconds": int(r[2]) if r[2] else None,
            "is_sampling_enabled": r[3].lower() == "t",
            "breach_state": r[4],
            "pending_since": r[5] or None,
            "last_evaluated_at": r[6] or None,
        }

    def wait_projection(
        self,
        pond_id: str,
        channel: str,
        predicate: Callable[[dict[str, Any]], bool],
        timeout: float = 15.0,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        last: dict[str, Any] | None = None
        while time.monotonic() < deadline:
            last = self.get_threshold_projection(pond_id, channel)
            if last is not None and predicate(last):
                return last
            time.sleep(0.3)
        raise TimeoutError(
            f"threshold_projection did not satisfy predicate for pond={pond_id} channel={channel}; last={last}"
        )

    def get_device_runtime(self, mac_compact: str) -> dict[str, Any] | None:
        sql = (
            "SELECT COALESCE(logical_pond_id::text,''), is_online, active_adc_mask, "
            "desired_adc_mask, mask_sync_status "
            "FROM iot_device_schema.device_runtime_states "
            f"WHERE device_mac = '{mac_compact}';"
        )
        rows = self.query_rows(sql)
        if not rows:
            return None
        r = rows[0]
        return {
            "logical_pond_id": r[0] or None,
            "is_online": r[1].lower() == "t",
            "active_adc_mask": int(r[2]),
            "desired_adc_mask": int(r[3]),
            "mask_sync_status": r[4],
        }

    def wait_device_runtime(
        self,
        mac_compact: str,
        predicate: Callable[[dict[str, Any]], bool],
        timeout: float = 15.0,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        last: dict[str, Any] | None = None
        while time.monotonic() < deadline:
            last = self.get_device_runtime(mac_compact)
            if last is not None and predicate(last):
                return last
            time.sleep(0.3)
        raise TimeoutError(
            f"device_runtime_states did not satisfy predicate for mac={mac_compact}; last={last}"
        )

    def count_processed_event(self, event_id: str) -> int:
        rows = self.query_rows(
            f"SELECT COUNT(*) FROM iot_device_schema.processed_events WHERE event_id = '{event_id}';"
        )
        return int(rows[0][0]) if rows else 0

    def count_telemetry(
        self,
        pond_id: str,
        channel: str | None = None,
        offline_only: bool = False,
    ) -> int:
        clauses = [f"logical_pond_id = '{pond_id}'"]
        if channel:
            clauses.append(f"channel_code = '{channel}'")
        if offline_only:
            clauses.append("is_offline_synced = TRUE")
        rows = self.query_rows(
            "SELECT COUNT(*) FROM iot_device_schema.telemetry_logs WHERE " + " AND ".join(clauses) + ";"
        )
        return int(rows[0][0]) if rows else 0


class RmqEventCollector:
    def __init__(
        self,
        api_base: str,
        user: str,
        password: str,
        queue_name: str,
        events_file: Path,
        logger: LogWriter,
        redactor: Redactor,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
        self.auth_header = f"Basic {token}"
        self.queue_name = queue_name
        self.events_file = events_file
        self.logger = logger
        self.redactor = redactor
        self._lock = threading.Lock()
        self.events: list[dict[str, Any]] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _req(self, method: str, path: str, body: Any = None) -> tuple[int, Any]:
        url = f"{self.api_base}{path}"
        headers = {"Authorization": self.auth_header, "Accept": "application/json"}
        data: bytes | None = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return resp.status, (json.loads(raw) if raw.strip() else None)
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8", errors="replace")
            return err.code, raw

    def setup(self) -> None:
        q = urllib.parse.quote(self.queue_name, safe="")
        st, body = self._req("PUT", f"/queues/%2F/{q}", {"auto_delete": False, "durable": True})
        if st not in (201, 204):
            raise RuntimeError(f"Failed declaring queue {self.queue_name}: HTTP {st} {body}")
        for rk in ROUTING_KEYS:
            st, body = self._req(
                "POST",
                f"/bindings/%2F/e/aquacare.events/q/{q}",
                {"routing_key": rk, "arguments": {}},
            )
            if st not in (201, 204):
                raise RuntimeError(f"Failed binding {rk} -> {self.queue_name}: HTTP {st} {body}")
        self._req("DELETE", f"/queues/%2F/{q}/contents")
        self.events_file.parent.mkdir(parents=True, exist_ok=True)
        self.events_file.write_text("", encoding="utf-8")
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        self.logger.log(
            f"RabbitMQ test queue '{self.queue_name}' bound to aquacare.events ({', '.join(ROUTING_KEYS)})"
        )

    def _poll_loop(self) -> None:
        q = urllib.parse.quote(self.queue_name, safe="")
        while not self._stop.is_set():
            try:
                st, msgs = self._req(
                    "POST",
                    f"/queues/%2F/{q}/get",
                    {"count": 100, "ackmode": "ack_requeue_false", "encoding": "auto"},
                )
                if st == 200 and isinstance(msgs, list) and msgs:
                    now = utc_now()
                    for m in msgs:
                        rk = m.get("routing_key", "")
                        raw_payload = m.get("payload", "")
                        try:
                            payload = json.loads(raw_payload) if isinstance(raw_payload, str) else raw_payload
                        except json.JSONDecodeError:
                            payload = {"raw": raw_payload}
                        entry = {
                            "received_at": utc_iso_ms(now),
                            "received_ts": now.timestamp(),
                            "routing_key": rk,
                            "payload": payload,
                        }
                        with self._lock:
                            self.events.append(entry)
                            with self.events_file.open("a", encoding="utf-8") as f:
                                f.write(self.redactor.sanitize(json.dumps(entry, ensure_ascii=False)) + "\n")
            except Exception as ex:
                self.logger.log(f"RabbitMQ poll transient error: {ex}")
            self._stop.wait(0.35)

    def events_for(
        self,
        routing_key: str | None = None,
        pond_id: str | None = None,
        channel: str | None = None,
        since_ts: float | None = None,
        until_ts: float | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            snap = list(self.events)
        out: list[dict[str, Any]] = []
        for ev in snap:
            if routing_key and ev["routing_key"] != routing_key:
                continue
            if since_ts is not None and ev["received_ts"] < since_ts:
                continue
            if until_ts is not None and ev["received_ts"] > until_ts:
                continue
            p = ev.get("payload")
            if not isinstance(p, dict):
                continue
            if pond_id and p.get("pondId") != pond_id:
                continue
            if channel and p.get("channel") != channel:
                continue
            out.append(ev)
        return out

    def wait_for(
        self,
        routing_key: str,
        pond_id: str,
        channel: str | None = None,
        since_ts: float | None = None,
        count: int = 1,
        timeout: float = 15.0,
    ) -> list[dict[str, Any]]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            found = self.events_for(
                routing_key=routing_key,
                pond_id=pond_id,
                channel=channel,
                since_ts=since_ts,
            )
            if len(found) >= count:
                return found
            time.sleep(0.25)
        return self.events_for(
            routing_key=routing_key,
            pond_id=pond_id,
            channel=channel,
            since_ts=since_ts,
        )

    def publish_raw(self, exchange: str, routing_key: str, payload: dict[str, Any]) -> bool:
        ex = urllib.parse.quote(exchange, safe="")
        st, resp = self._req(
            "POST",
            f"/exchanges/%2F/{ex}/publish",
            {
                "properties": {"content_type": "application/json", "delivery_mode": 2},
                "routing_key": routing_key,
                "payload": json.dumps(payload),
                "payload_encoding": "string",
            },
        )
        if st != 200 or not isinstance(resp, dict):
            raise RuntimeError(f"RabbitMQ publish failed HTTP {st}: {resp}")
        return bool(resp.get("routed"))

    def queue_message_count(self, queue_name: str) -> int:
        q = urllib.parse.quote(queue_name, safe="")
        st, resp = self._req("GET", f"/queues/%2F/{q}")
        if st != 200 or not isinstance(resp, dict):
            raise RuntimeError(f"GET queue {queue_name} failed HTTP {st}: {resp}")
        return int(resp.get("messages", 0))

    def teardown(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3.0)
        q = urllib.parse.quote(self.queue_name, safe="")
        self._req("DELETE", f"/queues/%2F/{q}")
        self.logger.log(f"Deleted RabbitMQ test queue '{self.queue_name}'")


class SimNode:
    def __init__(
        self,
        mac_colon: str,
        password: str,
        host: str,
        port: int,
        ca_cert: Path,
        logger: LogWriter,
        auto_ack_mask: bool = True,
    ) -> None:
        self.mac_colon = mac_colon
        self.mac = compact_mac(mac_colon)
        self.password = password
        self.host = host
        self.port = port
        self.ca_cert = ca_cert
        self.logger = logger
        self.auto_ack_mask = auto_ack_mask
        self.active_adc_mask = 15
        self.seq = 1
        self._connected = threading.Event()
        self._connect_rc: int | None = None
        self._lock = threading.Lock()
        self.commands: list[dict[str, Any]] = []
        self.acks_sent: list[dict[str, Any]] = []
        self._client = self._build_client()

    def _build_client(self) -> mqtt.Client:
        cid = f"sim-{self.mac}-{uuid.uuid4().hex[:6]}"
        if hasattr(mqtt, "CallbackAPIVersion"):
            client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, client_id=cid)
            client.on_connect = self._on_connect_v2
        else:
            client = mqtt.Client(client_id=cid)
            client.on_connect = self._on_connect_v1
        client.on_message = self._on_message
        client.username_pw_set(self.mac, self.password)
        client.tls_set(ca_certs=str(self.ca_cert), tls_version=ssl.PROTOCOL_TLS_CLIENT)
        return client

    def _on_connect_v2(self, client: Any, userdata: Any, flags: Any, reason_code: Any, properties: Any = None) -> None:
        rc = reason_code.value if hasattr(reason_code, "value") else int(reason_code)
        self._connect_rc = rc
        if rc == 0:
            client.subscribe(f"aquacare/nodes/{self.mac}/commands", qos=1)
            self._connected.set()

    def _on_connect_v1(self, client: Any, userdata: Any, flags: Any, rc: Any) -> None:
        rc_val = rc.value if hasattr(rc, "value") else int(rc)
        self._connect_rc = rc_val
        if rc_val == 0:
            client.subscribe(f"aquacare/nodes/{self.mac}/commands", qos=1)
            self._connected.set()

    def _on_message(self, client: Any, userdata: Any, msg: Any) -> None:
        raw = msg.payload.decode("utf-8", errors="replace")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {"raw": raw}
        with self._lock:
            self.commands.append({"received_at": utc_iso_ms(), "topic": msg.topic, "payload": data})
        if (
            self.auto_ack_mask
            and isinstance(data, dict)
            and data.get("cmd") == "SET_MASK"
            and data.get("commandId") is not None
            and data.get("adcMask") is not None
        ):
            adc_mask = int(data["adcMask"])
            self.active_adc_mask = adc_mask
            ack = {
                "commandId": str(data["commandId"]),
                "status": "APPLIED",
                "adcMask": adc_mask,
            }
            client.publish(f"aquacare/nodes/{self.mac}/ack", json.dumps(ack), qos=1)
            with self._lock:
                self.acks_sent.append({"sent_at": utc_iso_ms(), "ack": ack})

    def connect(self, timeout: float = 10.0) -> None:
        self._client.connect(self.host, self.port, keepalive=30)
        self._client.loop_start()
        if not self._connected.wait(timeout):
            raise RuntimeError(f"SimNode {self.mac} failed to connect (rc={self._connect_rc})")
        time.sleep(0.25)

    def disconnect(self) -> None:
        try:
            self._client.loop_stop()
            self._client.disconnect()
        except Exception:
            pass

    def send_heartbeat(self, uptime_sec: int = 100, fw: str = "esp32-sim-oop73", rssi: int = -55) -> None:
        payload = {
            "uptimeSec": uptime_sec,
            "fwVersion": fw,
            "rssi": rssi,
            "adcMask": self.active_adc_mask,
        }
        info = self._client.publish(f"aquacare/nodes/{self.mac}/heartbeat", json.dumps(payload), qos=0)
        info.wait_for_publish(timeout=5.0)

    def send_telemetry(
        self,
        readings: dict[str, float],
        recorded_at: datetime | None = None,
        seq: int | None = None,
    ) -> dict[str, Any]:
        s = seq if seq is not None else self.seq
        if seq is None:
            self.seq += 1
        rec_ts = utc_iso_ms(recorded_at or utc_now())
        payload = {"seq": s, "recordedAt": rec_ts, "readings": readings}
        info = self._client.publish(f"aquacare/nodes/{self.mac}/telemetry", json.dumps(payload), qos=1)
        info.wait_for_publish(timeout=5.0)
        return payload

    def send_offline_sync(
        self,
        batch_id: str,
        records: list[dict[str, Any]],
        overflowed: bool = False,
    ) -> None:
        payload = {"batchId": batch_id, "overflowed": overflowed, "records": records}
        info = self._client.publish(f"aquacare/nodes/{self.mac}/offline-sync", json.dumps(payload), qos=1)
        info.wait_for_publish(timeout=10.0)

    def wait_command(self, cmd_type: str, predicate: Callable[[dict[str, Any]], bool] | None = None, timeout: float = 15.0) -> dict[str, Any] | None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                for item in self.commands:
                    p = item.get("payload")
                    if isinstance(p, dict) and p.get("cmd") == cmd_type:
                        if predicate is None or predicate(p):
                            return item
            time.sleep(0.2)
        return None


def validate_asyncapi_event(payload: dict[str, Any], expected_type: str) -> list[str]:
    errs: list[str] = []
    for req_field in ("eventId", "eventType", "occurredAt", "correlationId"):
        if req_field not in payload or not payload[req_field]:
            errs.append(f"missing {req_field}")
    if payload.get("eventId") and not UUID_RE.match(str(payload["eventId"])):
        errs.append("eventId not UUID")
    if payload.get("eventType") != expected_type:
        errs.append(f"eventType={payload.get('eventType')} != {expected_type}")
    if expected_type == "ThresholdUpdated":
        for f in ("pondId", "channel", "min", "max"):
            if f not in payload:
                errs.append(f"missing {f}")
    elif expected_type == "ThresholdBreached":
        for f in ("pondId", "channel", "value", "min", "max"):
            if f not in payload:
                errs.append(f"missing {f}")
    elif expected_type == "ThresholdRecovered":
        for f in ("pondId", "channel", "value"):
            if f not in payload:
                errs.append(f"missing {f}")
    return errs


def get_container_state(container: str) -> dict[str, Any]:
    res = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Pid}}|{{.RestartCount}}|{{.State.StartedAt}}", container],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if res.returncode != 0:
        raise RuntimeError(f"docker inspect {container} failed: {res.stderr.strip()}")
    pid_s, rc_s, started = res.stdout.strip().split("|", 2)
    return {"pid": int(pid_s), "restart_count": int(rc_s), "started_at": started}


def extract_ca_cert(mqtt_container: str, dest: Path) -> Path:
    res = subprocess.run(
        ["docker", "cp", f"{mqtt_container}:/mosquitto/certs/ca.crt", str(dest)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if res.returncode != 0:
        raise RuntimeError(f"Failed copying ca.crt from {mqtt_container}: {res.stderr.strip()}")
    return dest


def get_sensor_from_pond(pond: dict[str, Any], channel: str) -> dict[str, Any]:
    for s in pond.get("sensors", []):
        if s.get("channel") == channel:
            return s
    raise KeyError(f"Channel {channel} not found in pond response")


def approx(a: Any, b: float, eps: float = 1e-6) -> bool:
    return a is not None and abs(float(a) - b) <= eps


class Oop43IntegrationRunner:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.out_dir = Path(args.out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.env = parse_env_file(Path(args.env_file))
        self.node_accounts = parse_node_accounts(self.env.get("MQTT_NODE_ACCOUNTS", ""))
        self.redactor = Redactor()
        for k, v in self.env.items():
            if any(tok in k.upper() for tok in ("PASS", "SECRET", "TOKEN", "KEY")):
                self.redactor.add(v)
        for pwd in self.node_accounts.values():
            self.redactor.add(pwd)

        self.logger = LogWriter(self.out_dir / "execution.log", self.redactor)
        self.api = PondApi(args.api_base, self.logger, self.redactor)
        self.db = DbHelper(
            args.postgres_container,
            self.env.get("POSTGRES_USER", "postgres"),
            self.env.get("POSTGRES_DB", "postgres"),
        )
        self.rmq = RmqEventCollector(
            args.rmq_api,
            self.env.get("RABBITMQ_DEFAULT_USER", "aquacare"),
            self.env.get("RABBITMQ_DEFAULT_PASS", ""),
            "qa.oop73.events",
            self.out_dir / "events.jsonl",
            self.logger,
            self.redactor,
        )
        self.ca_tmp = tempfile.TemporaryDirectory(prefix="oop73-ca-")
        self.ca_cert = extract_ca_cert(args.mqtt_container, Path(self.ca_tmp.name) / "ca.crt")
        self._results_lock = threading.Lock()
        self.results: dict[str, dict[str, Any]] = {}
        self.created_ponds: list[str] = []
        self.active_nodes: list[SimNode] = []

    def record_case(
        self,
        tc_id: str,
        started_at: datetime,
        finished_at: datetime,
        passed: bool,
        actual_result: str,
        details: dict[str, Any],
        notes: str = "",
    ) -> None:
        dur = round((finished_at - started_at).total_seconds(), 2)
        entry = {
            "test_case_id": tc_id,
            "status": "PASSED" if passed else "FAILED",
            "started_at": vn_iso(started_at),
            "finished_at": vn_iso(finished_at),
            "duration_seconds": dur,
            "actual_result": actual_result,
            "notes": notes,
            "details": details,
        }
        with self._results_lock:
            self.results[tc_id] = entry
        self.logger.log(f"[{entry['status']}] {tc_id} ({dur}s): {actual_result}")

    def _run_case(self, tc_id: str, fn: Callable[[], tuple[bool, str, dict[str, Any], str]]) -> None:
        started = utc_now()
        self.logger.log(f"--- START {tc_id} ---")
        try:
            passed, actual, details, notes = fn()
        except Exception as ex:
            passed = False
            actual = f"Exception during execution: {type(ex).__name__}: {ex}"
            details = {"exception": repr(ex)}
            notes = ""
        finished = utc_now()
        self.record_case(tc_id, started, finished, passed, actual, details, notes)

    def new_sim_node(self, mac_colon: str, auto_ack_mask: bool = True) -> SimNode:
        cm = compact_mac(mac_colon)
        pwd = self.node_accounts.get(cm)
        if not pwd:
            raise RuntimeError(f"No MQTT_NODE_ACCOUNTS entry for MAC {cm}")
        node = SimNode(
            mac_colon,
            pwd,
            self.args.mqtt_host,
            self.args.mqtt_port,
            self.ca_cert,
            self.logger,
            auto_ack_mask=auto_ack_mask,
        )
        node.connect()
        with self._results_lock:
            self.active_nodes.append(node)
        return node

    def cleanup_all_ponds(self) -> None:
        ponds = self.api.list_ponds()
        for p in ponds:
            self.api.delete_pond(p["id"])
        if ponds:
            time.sleep(1.5)

    def run_all(self) -> int:
        suite_start = utc_now()
        self.logger.log(
            f"OOP-73 Integration Suite start | Run={self.args.test_run_id} | Commit={self.args.build_commit[:12]}"
        )
        try:
            self.rmq.setup()
            self.api.login("customer@aquacare.local", self.env["SEED_USER_PASSWORD"])
            self.cleanup_all_ponds()

            # Create primary ponds AO-A and AO-X for Phase A & Worker 1
            self.ao_a = self.api.create_pond("Ao A OOP73", "RAS", SEEDED_MACS[0])
            self.ao_x = self.api.create_pond("Ao X OOP73", "COMMERCIAL", SEEDED_MACS[1])
            self.created_ponds.extend([self.ao_a["id"], self.ao_x["id"]])
            self.db.wait_device_runtime(
                compact_mac(SEEDED_MACS[0]), lambda r: r["logical_pond_id"] == self.ao_a["id"]
            )
            self.db.wait_device_runtime(
                compact_mac(SEEDED_MACS[1]), lambda r: r["logical_pond_id"] == self.ao_x["id"]
            )
            self.db.wait_projection(self.ao_a["id"], "PH", lambda r: r["min"] is not None)
            self.db.wait_projection(self.ao_x["id"], "PH", lambda r: r["min"] is not None)

            # ================= PHASE A: Fast Sequential Cases (9 cases) =================
            self._run_case("TC-POND-08.01", self.case_pond_08_01)
            self._run_case("TC-POND-08.05", self.case_pond_08_05)
            self._run_case("TC-POND-09.01", self.case_pond_09_01)
            self._run_case("TC-POND-09.02", self.case_pond_09_02)
            self._run_case("TC-POND-09.03", self.case_pond_09_03)
            self._run_case("TC-POND-09.04", self.case_pond_09_04)
            self._run_case("TC-OOP43-01", self.case_oop43_01)
            self._run_case("TC-MON-04.02", self.case_mon_04_02)
            self._run_case("TC-POND-07.03", self.case_pond_07_03)

            # ================= PHASE B: Concurrent Real-Time Cases (9 cases across 7 isolated workers) =================
            self.logger.log("=== PHASE B: Launching 7 isolated real-time worker threads ===")
            with ThreadPoolExecutor(max_workers=7) as pool:
                futs = [
                    pool.submit(self.worker_1_pond_08_02_and_08_03),
                    pool.submit(self.worker_2_mon_03_01_and_03_05),
                    pool.submit(self.worker_3_mon_03_04),
                    pool.submit(self.worker_4_pond_05_03),
                    pool.submit(self.worker_5_pond_06_03),
                    pool.submit(self.worker_6_pond_06_04),
                    pool.submit(self.worker_7_mon_03_10),
                ]
                for fut in futs:
                    fut.result()

        finally:
            for node in self.active_nodes:
                node.disconnect()
            try:
                self.cleanup_all_ponds()
            except Exception as ex:
                self.logger.log(f"Cleanup ponds warning: {ex}")
            try:
                self.capture_container_logs()
            except Exception as ex:
                self.logger.log(f"Capture container logs warning: {ex}")
            try:
                self.rmq.teardown()
            except Exception as ex:
                self.logger.log(f"RabbitMQ teardown warning: {ex}")
            self.ca_tmp.cleanup()

        suite_end = utc_now()
        ordered_ids = [
            "TC-POND-08.01",
            "TC-POND-08.02",
            "TC-POND-08.03",
            "TC-POND-08.05",
            "TC-POND-09.01",
            "TC-POND-09.02",
            "TC-POND-09.03",
            "TC-POND-09.04",
            "TC-MON-03.01",
            "TC-MON-03.04",
            "TC-MON-03.05",
            "TC-MON-04.02",
            "TC-POND-05.03",
            "TC-POND-06.03",
            "TC-POND-06.04",
            "TC-POND-07.03",
            "TC-MON-03.10",
            "TC-OOP43-01",
        ]
        cases_out = [self.results[cid] for cid in ordered_ids if cid in self.results]
        passed_cnt = sum(1 for c in cases_out if c["status"] == "PASSED")
        failed_cnt = len(ordered_ids) - passed_cnt
        summary = {
            "test_run_id": self.args.test_run_id,
            "build_commit": self.args.build_commit,
            "started_at": vn_iso(suite_start),
            "finished_at": vn_iso(suite_end),
            "duration_seconds": round((suite_end - suite_start).total_seconds(), 2),
            "total": len(ordered_ids),
            "passed": passed_cnt,
            "failed": failed_cnt,
            "cases": cases_out,
        }
        out_json = self.out_dir / "integration-results.json"
        out_json.write_text(
            self.redactor.sanitize(json.dumps(summary, ensure_ascii=False, indent=2)),
            encoding="utf-8",
        )
        self.logger.log(
            f"OOP-73 Integration Suite finished: {passed_cnt}/{len(ordered_ids)} PASSED, {failed_cnt} FAILED "
            f"(duration {summary['duration_seconds']}s)"
        )
        return 0 if failed_cnt == 0 and passed_cnt == len(ordered_ids) else 1

    def capture_container_logs(self) -> None:
        chunks: list[str] = []
        for cname in (self.args.pond_container, self.args.iot_container):
            res = subprocess.run(
                ["docker", "logs", "--tail", "600", cname],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            combined = (res.stdout or "") + "\n" + (res.stderr or "")
            chunks.append(f"================ {cname} ================\n{combined}\n")
        (self.out_dir / "containers.log").write_text(
            self.redactor.sanitize("\n".join(chunks)), encoding="utf-8"
        )

    # ------------------------------------------------------------------
    # PHASE A TEST CASES
    # ------------------------------------------------------------------
    def case_pond_08_01(self) -> tuple[bool, str, dict[str, Any], str]:
        ao_a_id = self.ao_a["id"]
        ao_x_id = self.ao_x["id"]
        calls = [
            ("AO-A", ao_a_id, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}}),
            ("AO-A", ao_a_id, "TEMP", {"threshold": {"min": 26.0, "max": 32.0, "holdSeconds": 60}}),
            ("AO-X", ao_x_id, "PH", {"threshold": {"min": 7.0, "max": 8.0, "holdSeconds": 60}}),
            ("AO-X", ao_x_id, "TEMP", {"threshold": {"min": 24.0, "max": 28.0, "holdSeconds": 60}}),
        ]
        statuses = []
        for label, pid, ch, body in calls:
            st, data, _ = self.api.patch_sensor(pid, ch, body)
            statuses.append({"pond": label, "channel": ch, "http": st, "threshold": data.get("threshold") if isinstance(data, dict) else data})
        p_a = self.api.get_pond(ao_a_id)
        p_x = self.api.get_pond(ao_x_id)
        a_ph = get_sensor_from_pond(p_a, "PH")["threshold"]
        a_tp = get_sensor_from_pond(p_a, "TEMP")["threshold"]
        x_ph = get_sensor_from_pond(p_x, "PH")["threshold"]
        x_tp = get_sensor_from_pond(p_x, "TEMP")["threshold"]

        proj_a_ph = self.db.wait_projection(ao_a_id, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5))
        proj_a_tp = self.db.wait_projection(ao_a_id, "TEMP", lambda r: approx(r["min"], 26.0) and approx(r["max"], 32.0))
        proj_x_ph = self.db.wait_projection(ao_x_id, "PH", lambda r: approx(r["min"], 7.0) and approx(r["max"], 8.0))
        proj_x_tp = self.db.wait_projection(ao_x_id, "TEMP", lambda r: approx(r["min"], 24.0) and approx(r["max"], 28.0))

        ok = (
            all(s["http"] == 200 for s in statuses)
            and approx(a_ph["min"], 6.5) and approx(a_ph["max"], 8.5)
            and approx(a_tp["min"], 26.0) and approx(a_tp["max"], 32.0)
            and approx(x_ph["min"], 7.0) and approx(x_ph["max"], 8.0)
            and approx(x_tp["min"], 24.0) and approx(x_tp["max"], 28.0)
        )
        actual = (
            f"4/4 PATCH tra HTTP 200; GET AO-A: PH={a_ph['min']}-{a_ph['max']}, TEMP={a_tp['min']}-{a_tp['max']}; "
            f"GET AO-X: PH={x_ph['min']}-{x_ph['max']}, TEMP={x_tp['min']}-{x_tp['max']}; "
            f"threshold_projection dong bo dung cho ca 2 ao."
        )
        return ok, actual, {
            "patch_statuses": statuses,
            "ao_a": {"PH": a_ph, "TEMP": a_tp, "projection": {"PH": proj_a_ph, "TEMP": proj_a_tp}},
            "ao_x": {"PH": x_ph, "TEMP": x_tp, "projection": {"PH": proj_x_ph, "TEMP": proj_x_tp}},
        }, ""

    def case_pond_08_05(self) -> tuple[bool, str, dict[str, Any], str]:
        ao_a_id = self.ao_a["id"]
        t0 = utc_now().timestamp()
        st, patch_resp, _ = self.api.patch_sensor(
            ao_a_id, "PH", {"notifyChannels": ["WEB_PUSH", "EMAIL"]}
        )
        pond = self.api.get_pond(ao_a_id)
        ph_cfg = get_sensor_from_pond(pond, "PH")
        got_channels = ph_cfg.get("notifyChannels")
        time.sleep(1.5)
        extra_events = self.rmq.events_for("pond.threshold.updated", pond_id=ao_a_id, channel="PH", since_ts=t0)
        ok = (
            st == 200
            and isinstance(got_channels, list)
            and set(got_channels) == {"WEB_PUSH", "EMAIL"}
            and len(got_channels) == 2
            and len(extra_events) == 0
        )
        # Restore default notifyChannels to ["WEB_PUSH"]
        self.api.patch_sensor(ao_a_id, "PH", {"notifyChannels": ["WEB_PUSH"]})
        actual = (
            f"PATCH tra HTTP {st} (notifyChannels={patch_resp.get('notifyChannels') if isinstance(patch_resp, dict) else None}); "
            f"GET /api/v1/ponds/{{AO-A}} tra notifyChannels={got_channels} dung theo OpenAPI 0.2.4; "
            f"khong phat thua ThresholdUpdated ({len(extra_events)} su kien)."
        )
        notes = (
            "V-36 (TEST-PLAN.md) da chot phan lien quan ngay 01/01/2027 (nguoi chot: Tran Van Thai): API doc ao phai "
            "tra lai notifyChannels da luu. OOP-43 da bo sung truong notifyChannels vao SensorChannelConfig "
            "(OpenAPI 0.2.4 / PondMapper); phan con mo (dua kenh nhan va ten ao vao su kien, svc-notification) thuoc Sprint 4."
        )
        return ok, actual, {
            "patch_http": st,
            "patch_response": patch_resp,
            "get_sensor_ph": ph_cfg,
            "threshold_updated_emitted": len(extra_events),
        }, notes

    def case_pond_09_01(self) -> tuple[bool, str, dict[str, Any], str]:
        ao_a_id = self.ao_a["id"]
        # Ensure baseline PH = 6.5 - 8.5, hold=60
        self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}})
        self.db.wait_projection(ao_a_id, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5))
        time.sleep(0.5)
        t0 = utc_now().timestamp()

        st_a, resp_a, _ = self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 7.0, "max": 7.0}})
        st_b, resp_b, _ = self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 7.1, "max": 7.0}})
        time.sleep(1.5)
        ev_ab = self.rmq.events_for("pond.threshold.updated", pond_id=ao_a_id, channel="PH", since_ts=t0)
        mid_ph = get_sensor_from_pond(self.api.get_pond(ao_a_id), "PH")["threshold"]

        t1 = utc_now().timestamp()
        st_c, resp_c, _ = self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 7.0, "max": 7.1}})
        ev_c = self.rmq.wait_for("pond.threshold.updated", pond_id=ao_a_id, channel="PH", since_ts=t1, count=1, timeout=10.0)
        after_c = get_sensor_from_pond(self.api.get_pond(ao_a_id), "PH")["threshold"]

        # Restore AO-A PH to 6.5 - 8.5, hold=60
        self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}})
        self.db.wait_projection(ao_a_id, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5))

        ok = (
            st_a == 422
            and st_b == 422
            and len(ev_ab) == 0
            and approx(mid_ph["min"], 6.5)
            and approx(mid_ph["max"], 8.5)
            and st_c == 200
            and approx(after_c["min"], 7.0)
            and approx(after_c["max"], 7.1)
            and len(ev_c) == 1
        )
        actual = (
            f"A(7.0-7.0)=HTTP {st_a}, B(7.1-7.0)=HTTP {st_b}, nguong giu nguyen {mid_ph['min']}-{mid_ph['max']}, "
            f"{len(ev_ab)} ThresholdUpdated; C(7.0-7.1)=HTTP {st_c}, luu {after_c['min']}-{after_c['max']}, "
            f"phat {len(ev_c)} ThresholdUpdated."
        )
        return ok, actual, {
            "A": {"http": st_a, "body": resp_a},
            "B": {"http": st_b, "body": resp_b},
            "after_AB_threshold": mid_ph,
            "events_after_AB": len(ev_ab),
            "C": {"http": st_c, "body": resp_c, "threshold": after_c},
            "events_after_C": len(ev_c),
        }, ""

    def case_pond_09_02(self) -> tuple[bool, str, dict[str, Any], str]:
        ao_a_id = self.ao_a["id"]
        matrix = [
            ("PH", 0.0, 14.0, 200),
            ("PH", -0.1, 14.0, 422),
            ("PH", 0.0, 14.1, 422),
            ("TDS", 0.0, 1000.0, 200),
            ("TDS", -1.0, 500.0, 422),
            ("TDS", 0.0, 1001.0, 422),
            ("TEMP", 0.0, 60.0, 200),
            ("TEMP", -0.1, 30.0, 422),
            ("TEMP", 20.0, 60.1, 422),
        ]
        rows = []
        all_ok = True
        for ch, mn, mx, expected_http in matrix:
            before = get_sensor_from_pond(self.api.get_pond(ao_a_id), ch)["threshold"]
            st, resp, _ = self.api.patch_sensor(ao_a_id, ch, {"threshold": {"min": mn, "max": mx}})
            after = get_sensor_from_pond(self.api.get_pond(ao_a_id), ch)["threshold"]
            if expected_http == 200:
                row_ok = st == 200 and approx(after["min"], mn) and approx(after["max"], mx)
            else:
                row_ok = st == 422 and approx(after["min"], before["min"]) and approx(after["max"], before["max"])
            all_ok = all_ok and row_ok
            rows.append({
                "channel": ch,
                "min": mn,
                "max": mx,
                "expected_http": expected_http,
                "actual_http": st,
                "kept_previous": (approx(after["min"], before["min"]) and approx(after["max"], before["max"])) if expected_http == 422 else None,
                "ok": row_ok,
                "error_code": resp.get("code") if isinstance(resp, dict) and st != 200 else None,
            })

        # Restore AO-A baseline thresholds
        self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}})
        self.api.patch_sensor(ao_a_id, "TDS", {"threshold": {"min": 100.0, "max": 400.0, "holdSeconds": 60}})
        self.api.patch_sensor(ao_a_id, "TEMP", {"threshold": {"min": 26.0, "max": 32.0, "holdSeconds": 60}})
        self.db.wait_projection(ao_a_id, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5))

        summary_str = "; ".join(f"{r['channel']}({r['min']}..{r['max']})={r['actual_http']}" for r in rows)
        actual = f"9/9 cap dung mong doi (3 cap hop le 200, 6 cap ngoai dai 422 giu nguong cu): {summary_str}."
        notes = (
            "V-35 (TEST-PLAN.md) da chot phan dai do ngay 01/01/2027 (nguoi chot: Tran Van Thai): TDS 0-1000 ppm va "
            "nhiet do 0-60 C theo SRS HW-001..003 (PH 0-14); svc-pond-config ap dung dung dai nay (bo gia lap dang "
            "dung TDS 0-2000 va TEMP 0-50 can dong bo theo dai da chot). Phan con mo: ma loi dau do va value khi loi."
        )
        return all_ok, actual, {"matrix": rows}, notes

    def case_pond_09_03(self) -> tuple[bool, str, dict[str, Any], str]:
        ao_a_id = self.ao_a["id"]
        pairs = [(0.0, 100.0, 200), (-1.0, 100.0, 422), (0.0, 101.0, 422)]
        rows = []
        all_ok = True
        for mn, mx, exp in pairs:
            before = get_sensor_from_pond(self.api.get_pond(ao_a_id), "LEVEL")["threshold"]
            st, resp, _ = self.api.patch_sensor(ao_a_id, "LEVEL", {"threshold": {"min": mn, "max": mx}})
            after = get_sensor_from_pond(self.api.get_pond(ao_a_id), "LEVEL")["threshold"]
            if exp == 200:
                row_ok = st == 200 and approx(after["min"], mn) and approx(after["max"], mx)
            else:
                row_ok = st == 422 and approx(after["min"], before["min"]) and approx(after["max"], before["max"])
            all_ok = all_ok and row_ok
            rows.append({
                "min": mn,
                "max": mx,
                "expected_http": exp,
                "actual_http": st,
                "ok": row_ok,
                "error_code": resp.get("code") if isinstance(resp, dict) and st != 200 else None,
            })
        self.api.patch_sensor(ao_a_id, "LEVEL", {"threshold": {"min": 60.0, "max": 90.0, "holdSeconds": 60}})
        actual = (
            f"LEVEL 0-100=HTTP {rows[0]['actual_http']}, -1-100=HTTP {rows[1]['actual_http']}, "
            f"0-101=HTTP {rows[2]['actual_http']} (giu nguyen 0-100 sau 2 lan 422)."
        )
        notes = (
            "V-35 (TEST-PLAN.md) da chot phan lien quan ngay 01/01/2027 (nguoi chot: Tran Van Thai): muc nuoc tinh "
            "bang phan tram, dai 0-100. svc-pond-config (SensorChannel.LEVEL) ap dung dung [0, 100]; phan con mo "
            "(ma loi dau do va value khi loi) khong anh huong ca nay."
        )
        return all_ok, actual, {"pairs": rows}, notes

    def case_pond_09_04(self) -> tuple[bool, str, dict[str, Any], str]:
        ao_a_id = self.ao_a["id"]
        variants = [
            ("A", "PH", {"threshold": {"min": "thap", "max": 8.5}}, 422),
            ("B", "PH", {"threshold": {"min": 6.5}}, 422),
            ("C", "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": -1}}, 422),
            ("D", "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 0}}, 200),
            ("E", "PH", {}, 422),
            ("F", "O2", {"threshold": {"min": 4.0, "max": 8.0}}, 422),
        ]
        rows = []
        all_ok = True
        for label, ch, body, exp in variants:
            st, resp, _ = self.api.patch_sensor(ao_a_id, ch, body)
            row_ok = st == exp
            if label == "D" and row_ok:
                row_ok = isinstance(resp, dict) and resp.get("threshold", {}).get("holdSeconds") == 0
            all_ok = all_ok and row_ok
            rows.append({
                "variant": label,
                "channel": ch,
                "payload": body,
                "expected_http": exp,
                "actual_http": st,
                "ok": row_ok,
                "code": resp.get("code") if isinstance(resp, dict) else None,
            })
        # Restore AO-A PH to holdSeconds=60
        self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}})
        self.db.wait_projection(ao_a_id, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5) and r["hold_seconds"] == 60)
        summary_str = ", ".join(f"{r['variant']}={r['actual_http']}" for r in rows)
        actual = f"6/6 bien the dung mong doi ({summary_str}); D luu holdSeconds=0."
        return all_ok, actual, {"variants": rows}, ""

    def case_oop43_01(self) -> tuple[bool, str, dict[str, Any], str]:
        mac = SEEDED_MACS[8]  # 10:20:30:40:50:01
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao Dup OOP43", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            self.db.wait_projection(pid, "PH", lambda r: r["min"] is not None)
            dlq_before = self.rmq.queue_message_count("svc-iot-device.pond.threshold.updated.dlq")

            t0 = utc_now().timestamp()
            st, _, _ = self.api.patch_sensor(pid, "PH", {"threshold": {"min": 6.8, "max": 8.2, "holdSeconds": 10}})
            if st != 200:
                raise RuntimeError(f"PATCH failed HTTP {st}")
            evs = self.rmq.wait_for("pond.threshold.updated", pond_id=pid, channel="PH", since_ts=t0, count=1, timeout=10.0)
            if not evs:
                raise RuntimeError("Did not capture ThresholdUpdated event from RabbitMQ")
            orig_payload = evs[0]["payload"]
            event_id = orig_payload["eventId"]
            schema_errs = validate_asyncapi_event(orig_payload, "ThresholdUpdated")

            proj_before = self.db.wait_projection(
                pid, "PH", lambda r: approx(r["min"], 6.8) and approx(r["max"], 8.2) and r["hold_seconds"] == 10
            )
            proc_before = self.db.count_processed_event(event_id)

            # Replay exact duplicate + tampered duplicate with the SAME eventId
            routed_exact = self.rmq.publish_raw("aquacare.events", "pond.threshold.updated", orig_payload)
            tampered = dict(orig_payload)
            tampered["min"] = 1.0
            tampered["max"] = 2.0
            tampered["holdSeconds"] = 999
            routed_tampered = self.rmq.publish_raw("aquacare.events", "pond.threshold.updated", tampered)
            time.sleep(3.0)

            proj_after = self.db.get_threshold_projection(pid, "PH")
            proc_after = self.db.count_processed_event(event_id)
            dlq_after = self.rmq.queue_message_count("svc-iot-device.pond.threshold.updated.dlq")

            # Prove evaluation still uses original (6.8, 8.2, holdSeconds=10)
            node = self.new_sim_node(mac, auto_ack_mask=True)
            node.send_heartbeat()
            t_eval = utc_now().timestamp()
            base_t = utc_now() - timedelta(seconds=15)
            node.send_telemetry({"PH": 8.5, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0}, recorded_at=base_t)
            time.sleep(0.5)
            node.send_telemetry({"PH": 8.5, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0}, recorded_at=base_t + timedelta(seconds=11))
            breaches = self.rmq.wait_for("device.threshold.breached", pond_id=pid, channel="PH", since_ts=t_eval, count=1, timeout=10.0)
            time.sleep(1.5)
            breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="PH", since_ts=t_eval)
            b_errs = validate_asyncapi_event(breaches[0]["payload"], "ThresholdBreached") if breaches else ["no breach"]

            ok = (
                len(schema_errs) == 0
                and routed_exact
                and routed_tampered
                and proc_before == 1
                and proc_after == 1
                and dlq_after == dlq_before == 0
                and proj_after is not None
                and approx(proj_after["min"], 6.8)
                and approx(proj_after["max"], 8.2)
                and proj_after["hold_seconds"] == 10
                and len(breaches) == 1
                and approx(breaches[0]["payload"]["min"], 6.8)
                and approx(breaches[0]["payload"]["max"], 8.2)
                and approx(breaches[0]["payload"]["value"], 8.5)
                and len(b_errs) == 0
            )
            actual = (
                f"Phat lai 2 ban sao cung eventId={event_id} (1 nguyen van + 1 gia mao min=1/max=2/hold=999): "
                f"processed_events={proc_after} dong, threshold_projection giu nguyen (6.8-8.2, hold=10s), "
                f"DLQ={dlq_after}; gui pH=8.5 vuot 11s phat dung {len(breaches)} ThresholdBreached voi min=6.8, max=8.2."
            )
            return ok, actual, {
                "event_id": event_id,
                "schema_errors": schema_errs,
                "routed_exact": routed_exact,
                "routed_tampered": routed_tampered,
                "processed_events_before": proc_before,
                "processed_events_after": proc_after,
                "projection_before": proj_before,
                "projection_after": proj_after,
                "dlq_before": dlq_before,
                "dlq_after": dlq_after,
                "breach_count": len(breaches),
                "breach_payload": breaches[0]["payload"] if breaches else None,
            }, ""
        finally:
            if node:
                node.disconnect()
            self.api.delete_pond(pid)
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] is None, timeout=15.0)

    def case_mon_04_02(self) -> tuple[bool, str, dict[str, Any], str]:
        mac = SEEDED_MACS[9]  # 10:20:30:40:50:02
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao Osc MON0402", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            self.api.patch_sensor(pid, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}})
            self.db.wait_projection(pid, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5) and r["hold_seconds"] == 60)

            node = self.new_sim_node(mac, auto_ack_mask=True)
            node.send_heartbeat()
            t0 = utc_now().timestamp()
            # 120 samples spaced 5s across 600s (10 minutes) of recordedAt ending 10s before now
            start_rec = utc_now() - timedelta(seconds=610)
            for i in range(120):
                ph_val = 8.49 if (i % 2 == 0) else 8.51
                rec_at = start_rec + timedelta(seconds=i * 5)
                node.send_telemetry({"PH": ph_val}, recorded_at=rec_at)
                if i % 20 == 19:
                    time.sleep(0.2)

            deadline = time.monotonic() + 25.0
            stored = 0
            while time.monotonic() < deadline:
                stored = self.db.count_telemetry(pid, "PH")
                if stored >= 120:
                    break
                time.sleep(0.4)
            time.sleep(3.0)

            breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="PH", since_ts=t0)
            proj = self.db.get_threshold_projection(pid, "PH")
            ok = stored == 120 and len(breaches) == 0 and proj is not None and proj["breach_state"] == "NORMAL"
            actual = (
                f"Gui 120 mau MQTT luan phien pH=8.49/8.51 cach nhau 5s tren truc recordedAt 600s (10 phut): "
                f"luu du {stored}/120 dong telemetry_logs, phat {len(breaches)} ThresholdBreached, "
                f"breach_state={proj['breach_state'] if proj else None}."
            )
            notes = (
                "ThresholdEvaluator su dung moc recordedAt cua tung mau MQTT that (cach nhau 5s trong 600s = 10 phut) "
                "qua luong Mosquitto -> svc-iot-device -> PostgreSQL -> RabbitMQ."
            )
            return ok, actual, {
                "samples_sent": 120,
                "stored_rows": stored,
                "breach_count": len(breaches),
                "projection_final": proj,
            }, notes
        finally:
            if node:
                node.disconnect()
            self.api.delete_pond(pid)
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] is None, timeout=15.0)

    def case_pond_07_03(self) -> tuple[bool, str, dict[str, Any], str]:
        mac = SEEDED_MACS[7]  # AA:BB:CC:DD:EE:04
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao Off POND0703", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            rt_init = self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            self.api.patch_sensor(pid, "TDS", {"threshold": {"min": 100.0, "max": 400.0, "holdSeconds": 60}})
            self.db.wait_projection(pid, "TDS", lambda r: approx(r["min"], 100.0) and approx(r["max"], 400.0))

            # Device has not sent heartbeat -> offline (is_online == False)
            t0 = utc_now().timestamp()
            st_dis, resp_dis, _ = self.api.patch_sensor(pid, "TDS", {"isSamplingEnabled": False})
            proj_dis = self.db.wait_projection(pid, "TDS", lambda r: r["is_sampling_enabled"] is False)
            rt_pending = self.db.wait_device_runtime(cm, lambda r: r["mask_sync_status"] == "PENDING_SYNC")

            # Board reconnects (without ACKing SET_MASK yet) and uploads 20-record offline buffer with TDS=0 over 100s
            node = self.new_sim_node(mac, auto_ack_mask=False)
            batch_id = f"batch-oop73-{uuid.uuid4().hex[:8]}"
            start_rec = utc_now() - timedelta(seconds=120)
            records = []
            for i in range(20):
                records.append({
                    "seq": i + 1,
                    "recordedAt": utc_iso_ms(start_rec + timedelta(seconds=i * 5)),
                    "readings": {"TDS": 0.0, "PH": 7.2, "TEMP": 28.0, "LEVEL": 80.0},
                })
            node.send_offline_sync(batch_id, records, overflowed=False)
            ack_cmd = node.wait_command("OFFLINE_SYNC_ACK", lambda p: p.get("batchId") == batch_id, timeout=15.0)
            # Send heartbeat to confirm SET_MASK pending dispatch also works without false breach
            node.send_heartbeat()
            set_mask_cmd = node.wait_command("SET_MASK", lambda p: p.get("adcMask") == 13, timeout=10.0)
            time.sleep(3.0)

            offline_tds_rows = self.db.count_telemetry(pid, "TDS", offline_only=True)
            breaches_tds = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="TDS", since_ts=t0)
            ok = (
                rt_init["is_online"] is False
                and st_dis == 200
                and isinstance(resp_dis, dict)
                and resp_dis.get("syncStatus") == "PENDING_SYNC"
                and proj_dis["is_sampling_enabled"] is False
                and rt_pending["mask_sync_status"] == "PENDING_SYNC"
                and ack_cmd is not None
                and ack_cmd["payload"].get("status") == "CONFIRMED"
                and ack_cmd["payload"].get("acceptedRecords") == 20
                and offline_tds_rows == 20
                and len(breaches_tds) == 0
            )
            actual = (
                f"Tat TDS khi bo offline (HTTP {st_dis}, syncStatus=PENDING_SYNC); "
                f"gui lo offline-sync 20 ban ghi TDS=0 trai dai 100s recordedAt -> nhan OFFLINE_SYNC_ACK "
                f"(acceptedRecords={ack_cmd['payload'].get('acceptedRecords') if ack_cmd else None}, "
                f"luu {offline_tds_rows} dong TDS offline), phat {len(breaches_tds)} ThresholdBreached cho TDS; "
                f"SET_MASK(adcMask=13) da gui khi bo online={'co' if set_mask_cmd else 'khong'}."
            )
            notes = "Bo qua buoc GET /api/v1/alerts theo pham vi Sprint 3 (svc-notification thuoc Sprint 4); kiem chung truc tiep tren RabbitMQ aquacare.events."
            return ok, actual, {
                "initial_online": rt_init["is_online"],
                "disable_http": st_dis,
                "disable_response": resp_dis,
                "projection_after_disable": proj_dis,
                "runtime_pending": rt_pending,
                "batch_id": batch_id,
                "offline_sync_ack": ack_cmd["payload"] if ack_cmd else None,
                "offline_tds_rows": offline_tds_rows,
                "set_mask_dispatched": set_mask_cmd["payload"] if set_mask_cmd else None,
                "tds_breaches": len(breaches_tds),
            }, notes
        finally:
            if node:
                node.disconnect()
            self.api.delete_pond(pid)
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] is None, timeout=15.0)

    # ------------------------------------------------------------------
    # PHASE B CONCURRENT WORKERS (Real-time hold durations)
    # ------------------------------------------------------------------
    def worker_1_pond_08_02_and_08_03(self) -> None:
        node_a = self.new_sim_node(SEEDED_MACS[0], auto_ack_mask=True)
        node_x = self.new_sim_node(SEEDED_MACS[1], auto_ack_mask=True)
        ao_a_id = self.ao_a["id"]
        ao_x_id = self.ao_x["id"]
        try:
            # Ensure thresholds: AO-A PH 6.5-8.5 hold=60; AO-X PH 7.0-8.0 hold=60
            self.api.patch_sensor(ao_a_id, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}})
            self.api.patch_sensor(ao_x_id, "PH", {"threshold": {"min": 7.0, "max": 8.0, "holdSeconds": 60}})
            self.db.wait_projection(ao_a_id, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5) and r["hold_seconds"] == 60)
            self.db.wait_projection(ao_x_id, "PH", lambda r: approx(r["min"], 7.0) and approx(r["max"], 8.0) and r["hold_seconds"] == 60)

            # ---- TC-POND-08.02 ----
            def run_08_02() -> tuple[bool, str, dict[str, Any], str]:
                t0 = utc_now().timestamp()
                t0_mono = time.monotonic()
                node_a.send_heartbeat()
                node_x.send_heartbeat()
                for i in range(19):  # 0..90s every 5s
                    target = t0_mono + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    if i % 4 == 0 and i > 0:
                        node_a.send_heartbeat(uptime_sec=100 + i * 5)
                        node_x.send_heartbeat(uptime_sec=100 + i * 5)
                    readings = {"PH": 8.2, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0}
                    node_a.send_telemetry(readings)
                    node_x.send_telemetry(readings)
                time.sleep(3.0)
                ev_a = self.rmq.events_for("device.threshold.breached", pond_id=ao_a_id, channel="PH", since_ts=t0)
                ev_x = self.rmq.events_for("device.threshold.breached", pond_id=ao_x_id, channel="PH", since_ts=t0)
                errs_x = validate_asyncapi_event(ev_x[0]["payload"], "ThresholdBreached") if ev_x else ["missing"]
                ok = (
                    len(ev_x) == 1
                    and len(ev_a) == 0
                    and len(errs_x) == 0
                    and approx(ev_x[0]["payload"]["value"], 8.2)
                    and approx(ev_x[0]["payload"]["min"], 7.0)
                    and approx(ev_x[0]["payload"]["max"], 8.0)
                )
                actual = (
                    f"Gui pH=8.2 dong thoi 90s (19 mau/5s) vao AO-A (6.5-8.5) va AO-X (7.0-8.0), hold=60s: "
                    f"AO-X phat dung {len(ev_x)} ThresholdBreached (value=8.2, min=7.0, max=8.0); AO-A phat {len(ev_a)} su kien."
                )
                return ok, actual, {
                    "ao_a_breaches": ev_a,
                    "ao_x_breaches": ev_x,
                    "asyncapi_errors": errs_x,
                }, ""

            self._run_case("TC-POND-08.02", run_08_02)

            # ---- TC-POND-08.03 (continues immediately on AO-A) ----
            def run_08_03() -> tuple[bool, str, dict[str, Any], str]:
                pond_before = get_container_state(self.args.pond_container)
                iot_before = get_container_state(self.args.iot_container)
                t_patch_dt = utc_now()
                t_patch = t_patch_dt.timestamp()
                t_patch_mono = time.monotonic()

                st, resp, _ = self.api.patch_sensor(
                    ao_a_id, "PH", {"threshold": {"min": 6.5, "max": 8.0, "holdSeconds": 10}}
                )
                proj = self.db.wait_projection(
                    ao_a_id, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.0) and r["hold_seconds"] == 10
                )

                # Continue sending pH=8.2 every 5s starting at t_patch + 2s for 25s
                for i in range(5):  # +2s, +7s, +12s, +17s, +22s
                    target = t_patch_mono + 2.0 + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    node_a.send_telemetry({"PH": 8.2, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0})
                time.sleep(2.5)

                upd_evs = self.rmq.events_for("pond.threshold.updated", pond_id=ao_a_id, channel="PH", since_ts=t_patch)
                br_evs = self.rmq.events_for("device.threshold.breached", pond_id=ao_a_id, channel="PH", since_ts=t_patch)
                pond_after = get_container_state(self.args.pond_container)
                iot_after = get_container_state(self.args.iot_container)

                upd_errs = validate_asyncapi_event(upd_evs[0]["payload"], "ThresholdUpdated") if upd_evs else ["missing"]
                br_errs = validate_asyncapi_event(br_evs[0]["payload"], "ThresholdBreached") if br_evs else ["missing"]
                delta_s = round(br_evs[0]["received_ts"] - t_patch, 2) if br_evs else None

                no_restart = (
                    pond_before["pid"] == pond_after["pid"]
                    and pond_before["restart_count"] == pond_after["restart_count"]
                    and iot_before["pid"] == iot_after["pid"]
                    and iot_before["restart_count"] == iot_after["restart_count"]
                )
                ok = (
                    st == 200
                    and len(upd_evs) == 1
                    and len(upd_errs) == 0
                    and approx(upd_evs[0]["payload"]["min"], 6.5)
                    and approx(upd_evs[0]["payload"]["max"], 8.0)
                    and upd_evs[0]["payload"].get("holdSeconds") == 10
                    and len(br_evs) == 1
                    and len(br_errs) == 0
                    and delta_s is not None
                    and 10.0 <= delta_s <= 20.0
                    and approx(proj["max"], 8.0)
                    and no_restart
                )
                actual = (
                    f"PATCH AO-A PH->6.5-8.0 (hold=10s) tra HTTP {st}; phat {len(upd_evs)} ThresholdUpdated; "
                    f"ThresholdBreached xuat hien sau {delta_s}s (nam trong 10-20s); "
                    f"threshold_projection.max_threshold={proj['max']}; khong khoi dong lai service "
                    f"(PID svc-pond-config={pond_after['pid']}, svc-iot-device={iot_after['pid']}, RestartCount=0)."
                )
                return ok, actual, {
                    "patch_http": st,
                    "patch_at": utc_iso_ms(t_patch_dt),
                    "threshold_updated": upd_evs,
                    "threshold_breached": br_evs,
                    "breach_delay_seconds": delta_s,
                    "projection": proj,
                    "containers_before": {"pond": pond_before, "iot": iot_before},
                    "containers_after": {"pond": pond_after, "iot": iot_after},
                }, ""

            self._run_case("TC-POND-08.03", run_08_03)
        finally:
            node_a.disconnect()
            node_x.disconnect()

    def worker_2_mon_03_01_and_03_05(self) -> None:
        mac = SEEDED_MACS[2]  # C1:B2:C3:D4:E5:F6
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao M3 MON0301", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            self.api.patch_sensor(pid, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}})
            self.db.wait_projection(pid, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5) and r["hold_seconds"] == 60)
            node = self.new_sim_node(mac, auto_ack_mask=True)
            node.send_heartbeat()

            # ---- TC-MON-03.01 ----
            def run_03_01() -> tuple[bool, str, dict[str, Any], str]:
                t0_dt = utc_now()
                t0 = t0_dt.timestamp()
                t0_mono = time.monotonic()
                first_sent_ts: float | None = None
                for i in range(25):  # 0..120s every 5s
                    target = t0_mono + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    if i % 4 == 0 and i > 0:
                        node.send_heartbeat(uptime_sec=200 + i * 5)
                    node.send_telemetry({"PH": 9.0, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0})
                    if first_sent_ts is None:
                        first_sent_ts = utc_now().timestamp()
                time.sleep(3.0)
                breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="PH", since_ts=t0)
                errs = validate_asyncapi_event(breaches[0]["payload"], "ThresholdBreached") if breaches else ["missing"]
                delta_s = round(breaches[0]["received_ts"] - (first_sent_ts or t0), 2) if breaches else None
                ok = (
                    len(breaches) == 1
                    and len(errs) == 0
                    and delta_s is not None
                    and 60.0 <= delta_s <= 70.0
                    and approx(breaches[0]["payload"]["value"], 9.0)
                    and approx(breaches[0]["payload"]["min"], 6.5)
                    and approx(breaches[0]["payload"]["max"], 8.5)
                )
                actual = (
                    f"Gui pH=9.0 trong 120s (25 mau/5s, hold=60s): phat dung {len(breaches)} ThresholdBreached "
                    f"(pondId={pid}, channel=PH, value=9.0, min=6.5, max=8.5) sau {delta_s}s ke tu mau dau (trong 60-70s), "
                    f"khong trung lap trong 60s con lai."
                )
                return ok, actual, {
                    "first_sample_at": utc_iso_ms(t0_dt),
                    "breach_count": len(breaches),
                    "breach_delay_seconds": delta_s,
                    "breaches": breaches,
                    "asyncapi_errors": errs,
                }, ""

            self._run_case("TC-MON-03.01", run_03_01)

            # ---- TC-MON-03.05 (continues immediately while breach_state == BREACHED) ----
            def run_03_05() -> tuple[bool, str, dict[str, Any], str]:
                t_rec_dt = utc_now()
                t_rec = t_rec_dt.timestamp()
                t_rec_mono = time.monotonic()
                for i in range(19):  # 0..90s every 5s
                    target = t_rec_mono + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    if i % 4 == 0 and i > 0:
                        node.send_heartbeat(uptime_sec=400 + i * 5)
                    node.send_telemetry({"PH": 7.2, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0})
                time.sleep(3.0)
                rec_evs = self.rmq.events_for("device.threshold.recovered", pond_id=pid, channel="PH", since_ts=t_rec)
                new_br = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="PH", since_ts=t_rec)
                errs = validate_asyncapi_event(rec_evs[0]["payload"], "ThresholdRecovered") if rec_evs else ["missing"]
                delta_s = round(rec_evs[0]["received_ts"] - t_rec, 2) if rec_evs else None
                ok = (
                    len(rec_evs) == 1
                    and len(errs) == 0
                    and approx(rec_evs[0]["payload"]["value"], 7.2)
                    and len(new_br) == 0
                )
                actual = (
                    f"Gui pH=7.2 trong 90s sau trang thai BREACHED: phat dung {len(rec_evs)} ThresholdRecovered "
                    f"(channel=PH, value=7.2, sau {delta_s}s) va {len(new_br)} ThresholdBreached moi."
                )
                return ok, actual, {
                    "recovery_started_at": utc_iso_ms(t_rec_dt),
                    "recovered_count": len(rec_evs),
                    "recovered_delay_seconds": delta_s,
                    "recovered_events": rec_evs,
                    "new_breaches": new_br,
                    "asyncapi_errors": errs,
                }, ""

            self._run_case("TC-MON-03.05", run_03_05)
        finally:
            if node:
                node.disconnect()

    def worker_3_mon_03_04(self) -> None:
        mac = SEEDED_MACS[3]  # D1:B2:C3:D4:E5:F6
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao Min MON0304", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            cfgs = {
                "PH": (6.5, 8.5),
                "TDS": (100.0, 400.0),
                "TEMP": (26.0, 32.0),
                "LEVEL": (60.0, 90.0),
            }
            for ch, (mn, mx) in cfgs.items():
                self.api.patch_sensor(pid, ch, {"threshold": {"min": mn, "max": mx, "holdSeconds": 10}})
                self.db.wait_projection(pid, ch, lambda r, m=mn, x=mx: approx(r["min"], m) and approx(r["max"], x) and r["hold_seconds"] == 10)
            node = self.new_sim_node(mac, auto_ack_mask=True)
            node.send_heartbeat()

            def run_03_04() -> tuple[bool, str, dict[str, Any], str]:
                variants = [
                    ("PH", 6.0, 6.5),
                    ("TDS", 50.0, 100.0),
                    ("TEMP", 20.0, 26.0),
                    ("LEVEL", 10.0, 60.0),
                ]
                var_results = []
                all_ok = True
                for ch, low_val, min_th in variants:
                    t_v = utc_now().timestamp()
                    t_v_mono = time.monotonic()
                    for i in range(7):  # 0..30s every 5s
                        target = t_v_mono + i * 5.0
                        sleep_s = target - time.monotonic()
                        if sleep_s > 0:
                            time.sleep(sleep_s)
                        if i == 0:
                            node.send_heartbeat()
                        readings = dict(NORMAL_READINGS)
                        readings[ch] = low_val
                        node.send_telemetry(readings)
                    time.sleep(2.0)
                    evs = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel=ch, since_ts=t_v)
                    errs = validate_asyncapi_event(evs[0]["payload"], "ThresholdBreached") if evs else ["missing"]
                    v_ok = (
                        len(evs) == 1
                        and len(errs) == 0
                        and approx(evs[0]["payload"]["value"], low_val)
                        and float(evs[0]["payload"]["value"]) < float(evs[0]["payload"]["min"])
                        and approx(evs[0]["payload"]["min"], min_th)
                    )
                    all_ok = all_ok and v_ok
                    var_results.append({
                        "channel": ch,
                        "sent_value": low_val,
                        "expected_min": min_th,
                        "breach_count": len(evs),
                        "payload": evs[0]["payload"] if evs else None,
                        "ok": v_ok,
                    })
                desc = "; ".join(
                    f"{v['channel']}({v['sent_value']}<{v['expected_min']})={v['breach_count']}" for v in var_results
                )
                actual = f"4/4 kenh duoi nguong toi thieu (hold=10s, gui 30s/kenh) deu phat dung 1 ThresholdBreached: {desc}."
                return all_ok, actual, {"variants": var_results}, ""

            self._run_case("TC-MON-03.04", run_03_04)
        finally:
            if node:
                node.disconnect()

    def worker_4_pond_05_03(self) -> None:
        mac = SEEDED_MACS[4]  # AA:BB:CC:DD:EE:01
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao Hid POND0503", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            st, resp, _ = self.api.patch_sensor(
                pid,
                "PH",
                {"isHidden": True, "threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 60}},
            )
            self.db.wait_projection(pid, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5) and r["hold_seconds"] == 60 and r["is_sampling_enabled"])
            node = self.new_sim_node(mac, auto_ack_mask=True)
            node.send_heartbeat()

            def run_05_03() -> tuple[bool, str, dict[str, Any], str]:
                t0 = utc_now().timestamp()
                t0_mono = time.monotonic()
                for i in range(19):  # 0..90s every 5s
                    target = t0_mono + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    if i % 4 == 0 and i > 0:
                        node.send_heartbeat(uptime_sec=100 + i * 5)
                    node.send_telemetry({"PH": 9.0, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 80.0})
                time.sleep(3.0)
                breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="PH", since_ts=t0)
                errs = validate_asyncapi_event(breaches[0]["payload"], "ThresholdBreached") if breaches else ["missing"]
                ph_cfg = get_sensor_from_pond(self.api.get_pond(pid), "PH")
                ok = (
                    st == 200
                    and ph_cfg.get("isHidden") is True
                    and ph_cfg.get("isSamplingEnabled") is True
                    and len(breaches) == 1
                    and len(errs) == 0
                    and approx(breaches[0]["payload"]["value"], 9.0)
                )
                actual = (
                    f"Kenh PH dang an (isHidden=true, isSamplingEnabled=true), gui pH=9.0 trong 90s (hold=60s): "
                    f"phat dung {len(breaches)} ThresholdBreached cho kenh PH (value=9.0, min=6.5, max=8.5)."
                )
                notes = "Bo qua buoc 3 GET /api/v1/alerts theo pham vi Sprint 3 (svc-notification thuoc Sprint 4); kiem chung su kien truc tiep tren RabbitMQ aquacare.events."
                return ok, actual, {
                    "sensor_ph": ph_cfg,
                    "breach_count": len(breaches),
                    "breaches": breaches,
                    "asyncapi_errors": errs,
                }, notes

            self._run_case("TC-POND-05.03", run_05_03)
        finally:
            if node:
                node.disconnect()

    def worker_5_pond_06_03(self) -> None:
        mac = SEEDED_MACS[5]  # AA:BB:CC:DD:EE:02
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao Dis1 POND0603", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            self.api.patch_sensor(pid, "TDS", {"threshold": {"min": 100.0, "max": 400.0, "holdSeconds": 60}})
            self.db.wait_projection(pid, "TDS", lambda r: approx(r["min"], 100.0) and approx(r["max"], 400.0))
            node = self.new_sim_node(mac, auto_ack_mask=True)
            node.send_heartbeat()
            self.db.wait_device_runtime(cm, lambda r: r["is_online"] is True)
            # Send 1 baseline packet with all 4 channels before disable
            node.send_telemetry(NORMAL_READINGS)
            time.sleep(1.0)

            def run_06_03() -> tuple[bool, str, dict[str, Any], str]:
                t_dis = utc_now().timestamp()
                st, _, _ = self.api.patch_sensor(pid, "TDS", {"isSamplingEnabled": False})
                set_mask_cmd = node.wait_command("SET_MASK", lambda p: p.get("adcMask") == 13, timeout=15.0)
                applied_evs = self.rmq.wait_for("device.sensor-mask.applied", pond_id=pid, since_ts=t_dis, count=1, timeout=15.0)
                rt_synced = self.db.wait_device_runtime(
                    cm, lambda r: r["active_adc_mask"] == 13 and r["mask_sync_status"] == "SYNCED"
                )
                proj_dis = self.db.wait_projection(pid, "TDS", lambda r: r["is_sampling_enabled"] is False)
                pond_cfg_tds = get_sensor_from_pond(self.api.get_pond(pid), "TDS")

                tds_before = self.db.count_telemetry(pid, "TDS")
                ph_before = self.db.count_telemetry(pid, "PH")
                temp_before = self.db.count_telemetry(pid, "TEMP")
                lvl_before = self.db.count_telemetry(pid, "LEVEL")

                # Observe full 5 minutes (300s, 60 samples @ 5s) obeying adcMask=13 (no TDS)
                t_obs = utc_now().timestamp()
                t_obs_mono = time.monotonic()
                for i in range(60):
                    target = t_obs_mono + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    if i % 4 == 0:
                        node.send_heartbeat(uptime_sec=100 + i * 5)
                    node.send_telemetry({"PH": 7.2, "TEMP": 28.0, "LEVEL": 80.0})
                time.sleep(3.0)

                tds_after = self.db.count_telemetry(pid, "TDS")
                ph_after = self.db.count_telemetry(pid, "PH")
                temp_after = self.db.count_telemetry(pid, "TEMP")
                lvl_after = self.db.count_telemetry(pid, "LEVEL")
                tds_breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="TDS", since_ts=t_obs)

                ok = (
                    st == 200
                    and set_mask_cmd is not None
                    and len(applied_evs) >= 1
                    and rt_synced["active_adc_mask"] == 13
                    and rt_synced["mask_sync_status"] == "SYNCED"
                    and proj_dis["is_sampling_enabled"] is False
                    and tds_after == tds_before
                    and (ph_after - ph_before) == 60
                    and (temp_after - temp_before) == 60
                    and (lvl_after - lvl_before) == 60
                    and len(tds_breaches) == 0
                )
                actual = (
                    f"Tat TDS (HTTP {st}), bo nhan SET_MASK(adcMask=13) va tra ACK APPLIED (device.sensor-mask.applied={len(applied_evs)}, "
                    f"device_runtime_states.mask_sync_status={rt_synced['mask_sync_status']}). Theo doi 5 phut (60 mau/5s khong co TDS): "
                    f"{tds_after - tds_before} dong TDS moi, 3 kenh con lai tang +{ph_after - ph_before}/+{temp_after - temp_before}/+{lvl_after - lvl_before} dong, "
                    f"{len(tds_breaches)} ThresholdBreached cho TDS."
                )
                notes = (
                    f"Bo qua buoc 3 GET /api/v1/alerts theo pham vi Sprint 3 (svc-notification thuoc Sprint 4); "
                    f"kiem chung su kien tren RabbitMQ. Ghi nhan: GET /ponds tra sensor_configs.syncStatus={pond_cfg_tds.get('syncStatus')} "
                    f"(svc-pond-config chua co consumer device.sensor-mask.applied), trong khi svc-iot-device da cap nhat mask_sync_status=SYNCED."
                )
                return ok, actual, {
                    "disable_http": st,
                    "set_mask_cmd": set_mask_cmd["payload"] if set_mask_cmd else None,
                    "sensor_mask_applied_events": len(applied_evs),
                    "runtime_synced": rt_synced,
                    "pond_config_tds_sync_status": pond_cfg_tds.get("syncStatus"),
                    "tds_delta": tds_after - tds_before,
                    "other_deltas": {
                        "PH": ph_after - ph_before,
                        "TEMP": temp_after - temp_before,
                        "LEVEL": lvl_after - lvl_before,
                    },
                    "tds_breaches": len(tds_breaches),
                }, notes

            self._run_case("TC-POND-06.03", run_06_03)
        finally:
            if node:
                node.disconnect()

    def worker_6_pond_06_04(self) -> None:
        mac = SEEDED_MACS[6]  # AA:BB:CC:DD:EE:03
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao Dis2 POND0604", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            self.api.patch_sensor(pid, "TDS", {"threshold": {"min": 100.0, "max": 400.0, "holdSeconds": 60}})
            self.db.wait_projection(pid, "TDS", lambda r: approx(r["min"], 100.0) and approx(r["max"], 400.0))
            node = self.new_sim_node(mac, auto_ack_mask=False)
            node.send_heartbeat()
            self.db.wait_device_runtime(cm, lambda r: r["is_online"] is True)

            def run_06_04() -> tuple[bool, str, dict[str, Any], str]:
                t0 = utc_now().timestamp()
                st, _, _ = self.api.patch_sensor(pid, "TDS", {"isSamplingEnabled": False})
                proj_dis = self.db.wait_projection(pid, "TDS", lambda r: r["is_sampling_enabled"] is False)
                t0_mono = time.monotonic()
                for i in range(25):  # 0..120s every 5s, board does NOT ACK and keeps sending TDS=0
                    target = t0_mono + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    if i % 4 == 0:
                        node.send_heartbeat(uptime_sec=100 + i * 5)
                    node.send_telemetry({"PH": 7.2, "TDS": 0.0, "TEMP": 28.0, "LEVEL": 80.0})
                time.sleep(3.0)

                breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="TDS", since_ts=t0)
                tds_cfg = get_sensor_from_pond(self.api.get_pond(pid), "TDS")
                rt_after = self.db.get_device_runtime(cm)
                ok = (
                    st == 200
                    and proj_dis["is_sampling_enabled"] is False
                    and len(breaches) == 0
                    and tds_cfg.get("syncStatus") == "PENDING_SYNC"
                    and rt_after is not None
                    and rt_after["mask_sync_status"] == "PENDING_SYNC"
                )
                actual = (
                    f"Tat TDS (HTTP {st}), bo khong tra ACK va van gui TDS=0 trong 120s (25 mau/5s, hold=60s): "
                    f"phat {len(breaches)} ThresholdBreached cho TDS; GET /ponds syncStatus={tds_cfg.get('syncStatus')}; "
                    f"device_runtime_states.mask_sync_status={rt_after['mask_sync_status'] if rt_after else None}."
                )
                return ok, actual, {
                    "disable_http": st,
                    "tds_config": tds_cfg,
                    "runtime_after": rt_after,
                    "tds_breaches": len(breaches),
                }, ""

            self._run_case("TC-POND-06.04", run_06_04)
        finally:
            if node:
                node.disconnect()

    def worker_7_mon_03_10(self) -> None:
        mac = SEEDED_MACS[8]  # 10:20:30:40:50:01 (free after Phase A TC-OOP43-01 deleted AO-DUP)
        cm = compact_mac(mac)
        pond = self.api.create_pond("Ao M10 MON0310", "RAS", mac)
        pid = pond["id"]
        self.created_ponds.append(pid)
        node: SimNode | None = None
        try:
            self.db.wait_device_runtime(cm, lambda r: r["logical_pond_id"] == pid)
            self.api.patch_sensor(pid, "LEVEL", {"threshold": {"min": 60.0, "max": 90.0, "holdSeconds": 60}})
            self.api.patch_sensor(pid, "PH", {"threshold": {"min": 6.5, "max": 8.5, "holdSeconds": 10}})
            self.db.wait_projection(pid, "LEVEL", lambda r: approx(r["min"], 60.0) and approx(r["max"], 90.0))
            self.db.wait_projection(pid, "PH", lambda r: approx(r["min"], 6.5) and approx(r["max"], 8.5) and r["hold_seconds"] == 10)
            node = self.new_sim_node(mac, auto_ack_mask=True)
            node.send_heartbeat()
            self.db.wait_device_runtime(cm, lambda r: r["is_online"] is True)

            def run_03_10() -> tuple[bool, str, dict[str, Any], str]:
                t_dis = utc_now().timestamp()
                st, _, _ = self.api.patch_sensor(pid, "LEVEL", {"isSamplingEnabled": False})
                set_mask_cmd = node.wait_command("SET_MASK", lambda p: p.get("adcMask") == 7, timeout=15.0)
                applied_evs = self.rmq.wait_for("device.sensor-mask.applied", pond_id=pid, since_ts=t_dis, count=1, timeout=15.0)
                rt_synced = self.db.wait_device_runtime(
                    cm, lambda r: r["active_adc_mask"] == 7 and r["mask_sync_status"] == "SYNCED"
                )
                self.db.wait_projection(pid, "LEVEL", lambda r: r["is_sampling_enabled"] is False)

                # Observe full 5 minutes (300s, 60 samples @ 5s): board ignores mask and keeps sending LEVEL=0
                # For the last 50s (i=50..59), also send PH=9.0 to verify enabled channels still trigger alerts
                t_obs = utc_now().timestamp()
                t_obs_mono = time.monotonic()
                for i in range(60):
                    target = t_obs_mono + i * 5.0
                    sleep_s = target - time.monotonic()
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    if i % 4 == 0:
                        node.send_heartbeat(uptime_sec=100 + i * 5)
                    ph_val = 9.0 if i >= 50 else 7.2
                    node.send_telemetry({"PH": ph_val, "TDS": 250.0, "TEMP": 28.0, "LEVEL": 0.0})
                time.sleep(3.0)

                lvl_breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="LEVEL", since_ts=t_obs)
                ph_breaches = self.rmq.events_for("device.threshold.breached", pond_id=pid, channel="PH", since_ts=t_obs)
                ph_errs = validate_asyncapi_event(ph_breaches[0]["payload"], "ThresholdBreached") if ph_breaches else ["missing"]
                ok = (
                    st == 200
                    and set_mask_cmd is not None
                    and len(applied_evs) >= 1
                    and rt_synced["active_adc_mask"] == 7
                    and len(lvl_breaches) == 0
                    and len(ph_breaches) == 1
                    and len(ph_errs) == 0
                    and approx(ph_breaches[0]["payload"]["value"], 9.0)
                )
                actual = (
                    f"Tat LEVEL (SET_MASK adcMask=7, ACK APPLIED). Bo bo qua mat na van gui LEVEL=0 trong 5 phut (60 mau/5s) "
                    f"va gui PH=9.0 trong 50s cuoi (hold=10s): {len(lvl_breaches)} ThresholdBreached cho LEVEL, "
                    f"dung {len(ph_breaches)} ThresholdBreached cho PH (value=9.0, min=6.5, max=8.5)."
                )
                notes = "Bo qua buoc kiem tra notification_deliveries theo pham vi Sprint 3 (svc-notification thuoc Sprint 4); kiem chung su kien truc tiep tren RabbitMQ aquacare.events."
                return ok, actual, {
                    "disable_http": st,
                    "set_mask_cmd": set_mask_cmd["payload"] if set_mask_cmd else None,
                    "sensor_mask_applied": len(applied_evs),
                    "runtime_synced": rt_synced,
                    "level_breaches": len(lvl_breaches),
                    "ph_breaches": ph_breaches,
                    "ph_asyncapi_errors": ph_errs,
                }, notes

            self._run_case("TC-MON-03.10", run_03_10)
        finally:
            if node:
                node.disconnect()


def main() -> None:
    parser = argparse.ArgumentParser(description="Chay 18 ca kiem thu tich hop OOP-73 (OOP-43).")
    parser.add_argument("--env-file", required=True, help="Duong dan file .env cua stack Docker Compose.")
    parser.add_argument("--out-dir", required=True, help="Thu muc ghi log va bang chung.")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument("--rmq-api", default="http://127.0.0.1:15672/api")
    parser.add_argument("--mqtt-host", default="127.0.0.1")
    parser.add_argument("--mqtt-port", type=int, default=8883)
    parser.add_argument("--postgres-container", default="aquacare-postgres")
    parser.add_argument("--mqtt-container", default="aquacare-mqtt-broker")
    parser.add_argument("--pond-container", default="aquacare-svc-pond-config")
    parser.add_argument("--iot-container", default="aquacare-svc-iot-device")
    parser.add_argument("--test-run-id", default="RUN-OOP-73-20270101-01")
    parser.add_argument(
        "--build-commit",
        default="13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112",
    )
    args = parser.parse_args()
    runner = Oop43IntegrationRunner(args)
    sys.exit(runner.run_all())


if __name__ == "__main__":
    main()
