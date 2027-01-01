#!/usr/bin/env python3
"""Công cụ hỗ trợ kiểm chứng tự động trên bo ESP32-S3 thật cho OOP-68.

Các lệnh con:
  - heartbeat-watch : Theo dõi heartbeat 10 phút (600s), kiểm số bản tin tối thiểu, khoảng 15..30s & contracts/asyncapi.yaml (TC-OOP33-02)
  - wifi-flap       : Ghi nhận 5 lần mất/có lại heartbeat khi tắt bật WiFi và tính thời gian từng lần (TC-OOP33-04)
  - offline-watch   : Đo 3 lần rút nguồn bo thật tới khi báo Offline <= 95s theo quyết định V-14 (TC-DEV-04.02)
  - check-portal    : Kiểm tra GET /api/status sau khi đổi WiFi, xác nhận không rò rỉ mật khẩu (TC-OOP33-05)

Bảo mật: mật khẩu và JWT lấy từ biến môi trường (`OOP68_MQTT_PASS`, `OOP68_PORTAL_PASS`, `OOP68_JWT_TOKEN`),
KHÔNG nhận qua tham số dòng lệnh và KHÔNG bao giờ ghi vào tệp bằng chứng.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import socket
import ssl
import struct
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt

VN_TZ = timezone(timedelta(hours=7))
WS_MAGIC_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
DEFAULT_BOUNDARY_GAP_GRACE_SEC = 2.0


def now_iso() -> str:
    return datetime.now(VN_TZ).isoformat(timespec="milliseconds")


def normalize_mac(mac: str) -> str:
    return mac.replace(":", "").replace("-", "").strip().upper()


def calc_min_heartbeat_messages(duration_sec: int, max_interval_sec: float) -> int:
    """Tính số bản tin heartbeat tối thiểu theo thời lượng đo và biên trên chu kỳ.

    Với cấu hình chuẩn TC-OOP33-02 (`duration=600s`, `max_interval=30.0s`),
    ngưỡng tối thiểu là `floor(600 / 30) - 1 = 19` bản tin (tránh báo đạt sai khi chỉ nhận 2 gói).
    """
    return max(2, int(duration_sec // max_interval_sec) - 1)


def validate_heartbeat_payload(raw: str) -> tuple[bool, list[str], dict[str, Any] | None]:
    errors: list[str] = []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return False, [f"invalid JSON: {exc}"], None
    if not isinstance(data, dict):
        return False, ["payload is not a JSON object"], None
    if "uptimeSec" not in data or not isinstance(data["uptimeSec"], int) or isinstance(data["uptimeSec"], bool) or data["uptimeSec"] < 0:
        errors.append(f"invalid uptimeSec: {data.get('uptimeSec')!r}")
    if "fwVersion" not in data or not isinstance(data["fwVersion"], str) or not (1 <= len(data["fwVersion"]) <= 64):
        errors.append(f"invalid fwVersion: {data.get('fwVersion')!r}")
    if "rssi" in data and (not isinstance(data["rssi"], int) or isinstance(data["rssi"], bool)):
        errors.append(f"invalid rssi: {data.get('rssi')!r}")
    extra = set(data.keys()) - {"uptimeSec", "fwVersion", "rssi"}
    if extra:
        errors.append(f"unexpected keys: {sorted(extra)}")
    return len(errors) == 0, errors, data


def evaluate_heartbeat_watch(
    events: list[dict[str, Any]],
    *,
    duration_sec: int,
    watch_start_mono: float,
    watch_end_mono: float,
    min_interval_sec: float = 15.0,
    max_interval_sec: float = 30.0,
    min_messages: int | None = None,
    expected_fw_version: str | None = None,
) -> dict[str, Any]:
    required_min_messages = (
        min_messages if min_messages is not None else calc_min_heartbeat_messages(duration_sec, max_interval_sec)
    )
    max_boundary_gap_sec = round(max_interval_sec + DEFAULT_BOUNDARY_GAP_GRACE_SEC, 3)

    deltas = [e["delta_sec"] for e in events if e["delta_sec"] is not None]
    out_of_range = [
        e for e in events if e["delta_sec"] is not None and not (min_interval_sec <= e["delta_sec"] <= max_interval_sec)
    ]
    invalid_schema = [e for e in events if not e["schema_valid"]]
    invalid_qos_or_retain = [e for e in events if e.get("qos") != 0 or bool(e.get("retain"))]
    invalid_fw_version = [
        e
        for e in events
        if expected_fw_version
        and isinstance(e.get("payload"), dict)
        and e["payload"].get("fwVersion") != expected_fw_version
    ]
    non_increasing_uptime: list[tuple[int, int]] = []
    for prev, cur in zip(events, events[1:]):
        if isinstance(prev["payload"], dict) and isinstance(cur["payload"], dict):
            prev_up = prev["payload"].get("uptimeSec")
            cur_up = cur["payload"].get("uptimeSec")
            if isinstance(prev_up, int) and isinstance(cur_up, int) and cur_up <= prev_up:
                non_increasing_uptime.append((prev["index"], cur["index"]))

    initial_gap_sec = round(events[0]["mono"] - watch_start_mono, 3) if events else None
    trailing_gap_sec = round(watch_end_mono - events[-1]["mono"], 3) if events else None
    initial_gap_ok = initial_gap_sec is not None and initial_gap_sec <= max_boundary_gap_sec
    trailing_gap_ok = trailing_gap_sec is not None and trailing_gap_sec <= max_boundary_gap_sec

    failure_reasons: list[str] = []
    if len(events) < required_min_messages:
        failure_reasons.append(
            f"total_messages={len(events)} < min_messages_required={required_min_messages}"
        )
    if out_of_range:
        failure_reasons.append(
            f"{len(out_of_range)} khoảng cách delta nằm ngoài [{min_interval_sec}, {max_interval_sec}]s"
        )
    if invalid_schema:
        failure_reasons.append(f"{len(invalid_schema)} bản tin sai schema MqttHeartbeat")
    if invalid_qos_or_retain:
        failure_reasons.append(f"{len(invalid_qos_or_retain)} bản tin vi phạm QoS=0 hoặc retain=false")
    if invalid_fw_version:
        failure_reasons.append(
            f"{len(invalid_fw_version)} bản tin sai fwVersion kỳ vọng ({expected_fw_version})"
        )
    if non_increasing_uptime:
        failure_reasons.append(f"uptimeSec không tăng đơn điệu ở các cặp {non_increasing_uptime}")
    if not initial_gap_ok:
        failure_reasons.append(
            f"khoảng chờ bản tin đầu tiên ({initial_gap_sec}s) vượt ngưỡng {max_boundary_gap_sec}s"
        )
    if not trailing_gap_ok:
        failure_reasons.append(
            f"khoảng im lặng cuối phiên ({trailing_gap_sec}s) vượt ngưỡng {max_boundary_gap_sec}s"
        )

    passed = len(failure_reasons) == 0
    return {
        "duration_requested_sec": duration_sec,
        "actual_elapsed_sec": round(watch_end_mono - watch_start_mono, 3),
        "min_interval_sec": min_interval_sec,
        "max_interval_sec": max_interval_sec,
        "min_messages_required": required_min_messages,
        "expected_fw_version": expected_fw_version,
        "total_messages": len(events),
        "min_delta_sec": min(deltas) if deltas else None,
        "max_delta_sec": max(deltas) if deltas else None,
        "initial_gap_sec": initial_gap_sec,
        "trailing_gap_sec": trailing_gap_sec,
        "max_boundary_gap_sec": max_boundary_gap_sec,
        "out_of_range_count": len(out_of_range),
        "invalid_schema_count": len(invalid_schema),
        "invalid_qos_or_retain_count": len(invalid_qos_or_retain),
        "invalid_fw_version_count": len(invalid_fw_version),
        "non_monotonic_uptime_pairs": non_increasing_uptime,
        "failure_reasons": failure_reasons,
        "status": "PASSED" if passed else "FAILED",
    }


def cmd_heartbeat_watch(args: argparse.Namespace) -> int:
    password = os.environ.get("OOP68_MQTT_PASS", "")
    if not password:
        print("ERROR: Thiếu biến môi trường OOP68_MQTT_PASS.", file=sys.stderr)
        return 2
    if args.duration <= 0:
        print("ERROR: --duration phải lớn hơn 0.", file=sys.stderr)
        return 2
    if args.min_interval <= 0 or args.max_interval < args.min_interval:
        print("ERROR: --min-interval và --max-interval không hợp lệ.", file=sys.stderr)
        return 2
    if args.min_messages is not None and args.min_messages < 2:
        print("ERROR: --min-messages phải >= 2.", file=sys.stderr)
        return 2

    required_min_messages = (
        args.min_messages
        if args.min_messages is not None
        else calc_min_heartbeat_messages(args.duration, args.max_interval)
    )

    mac = normalize_mac(args.mac)
    topic = f"aquacare/nodes/{mac}/heartbeat"
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    events: list[dict[str, Any]] = []
    lock = threading.Lock()
    connected = threading.Event()

    def on_connect(client, userdata, flags, reason_code, properties):
        rc_val = reason_code.value if hasattr(reason_code, "value") else int(reason_code)
        if rc_val == 0:
            client.subscribe(topic, qos=0)
            connected.set()

    def on_message(client, userdata, msg):
        ts_mono = time.monotonic()
        ts_wall = now_iso()
        raw = msg.payload.decode("utf-8", errors="replace")
        valid, errs, parsed = validate_heartbeat_payload(raw)
        with lock:
            delta = round(ts_mono - events[-1]["mono"], 3) if events else None
            events.append(
                {
                    "index": len(events) + 1,
                    "received_at": ts_wall,
                    "mono": ts_mono,
                    "delta_sec": delta,
                    "qos": msg.qos,
                    "retain": msg.retain,
                    "schema_valid": valid,
                    "schema_errors": errs,
                    "payload": parsed if parsed is not None else raw,
                }
            )
            print(
                f"[{ts_wall}] #{len(events)} delta={delta}s qos={msg.qos} retain={msg.retain} "
                f"valid={valid} payload={raw}"
            )

    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv311)
    client.username_pw_set(args.user, password)
    client.tls_set(ca_certs=str(args.cafile), tls_version=ssl.PROTOCOL_TLS_CLIENT)
    client.tls_insecure_set(False)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(args.host, args.port, keepalive=60)
    client.loop_start()
    if not connected.wait(15.0):
        client.loop_stop()
        print("ERROR: Không kết nối được broker MQTTS.", file=sys.stderr)
        return 1

    print(
        f"Listening {topic} for {args.duration}s "
        f"(min_messages={required_min_messages}, delta=[{args.min_interval}, {args.max_interval}]s)..."
    )
    started = now_iso()
    watch_start_mono = time.monotonic()
    try:
        end_at = watch_start_mono + args.duration
        while time.monotonic() < end_at:
            time.sleep(0.5)
    finally:
        watch_end_mono = time.monotonic()
        client.disconnect()
        client.loop_stop()

    finished = now_iso()
    with lock:
        events_snapshot = list(events)

    metrics = evaluate_heartbeat_watch(
        events_snapshot,
        duration_sec=args.duration,
        watch_start_mono=watch_start_mono,
        watch_end_mono=watch_end_mono,
        min_interval_sec=args.min_interval,
        max_interval_sec=args.max_interval,
        min_messages=required_min_messages,
        expected_fw_version=args.expected_fw_version,
    )
    sanitized_events = [{k: v for k, v in e.items() if k != "mono"} for e in events_snapshot]
    summary = {
        "test_case_id": "TC-OOP33-02",
        "mac": mac,
        "topic": topic,
        "started_at": started,
        "finished_at": finished,
        **metrics,
        "events": sanitized_events,
    }
    (out_dir / "heartbeat_watch.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        f"Summary: {summary['status']} | total={summary['total_messages']}/{summary['min_messages_required']} "
        f"min={summary['min_delta_sec']}s max={summary['max_delta_sec']}s "
        f"gaps=({summary['initial_gap_sec']}s, {summary['trailing_gap_sec']}s)"
    )
    if summary["failure_reasons"]:
        for reason in summary["failure_reasons"]:
            print(f"  FAIL: {reason}", file=sys.stderr)
    return 0 if summary["status"] == "PASSED" else 1


def cmd_wifi_flap(args: argparse.Namespace) -> int:
    password = os.environ.get("OOP68_MQTT_PASS", "")
    if not password:
        print("ERROR: Thiếu biến môi trường OOP68_MQTT_PASS.", file=sys.stderr)
        return 2

    mac = normalize_mac(args.mac)
    topic = f"aquacare/nodes/{mac}/heartbeat"
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    hb_event = threading.Event()
    latest_hb: dict[str, Any] = {}
    connected = threading.Event()

    def on_connect(client, userdata, flags, reason_code, properties):
        rc_val = reason_code.value if hasattr(reason_code, "value") else int(reason_code)
        if rc_val == 0:
            client.subscribe(topic, qos=0)
            connected.set()

    def on_message(client, userdata, msg):
        raw = msg.payload.decode("utf-8", errors="replace")
        _, _, parsed = validate_heartbeat_payload(raw)
        latest_hb["received_at"] = now_iso()
        latest_hb["mono"] = time.monotonic()
        latest_hb["payload"] = parsed or raw
        hb_event.set()

    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv311)
    client.username_pw_set(args.user, password)
    client.tls_set(ca_certs=str(args.cafile), tls_version=ssl.PROTOCOL_TLS_CLIENT)
    client.tls_insecure_set(False)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(args.host, args.port, keepalive=60)
    client.loop_start()
    if not connected.wait(15.0):
        client.loop_stop()
        print("ERROR: Không kết nối được broker MQTTS.", file=sys.stderr)
        return 1

    cycles_log: list[dict[str, Any]] = []
    try:
        for i in range(1, args.cycles + 1):
            input(f"[Chu kỳ {i}/{args.cycles}] TẮT điểm phát WiFi riêng, chờ >= 20s, rồi nhấn Enter ngay khi BẬT LẠI WiFi...")
            t_on_iso = now_iso()
            t_on_mono = time.monotonic()
            hb_event.clear()
            ok = hb_event.wait(timeout=args.reconnect_timeout)
            if ok:
                reconnect_sec = round(latest_hb["mono"] - t_on_mono, 3)
                rec = {
                    "cycle": i,
                    "wifi_on_at": t_on_iso,
                    "first_heartbeat_at": latest_hb["received_at"],
                    "reconnect_seconds": reconnect_sec,
                    "payload": latest_hb["payload"],
                    "reconnected": True,
                }
                print(f"  -> Chu kỳ {i}: Nối lại sau {reconnect_sec}s | payload={latest_hb['payload']}")
            else:
                rec = {
                    "cycle": i,
                    "wifi_on_at": t_on_iso,
                    "first_heartbeat_at": None,
                    "reconnect_seconds": None,
                    "payload": None,
                    "reconnected": False,
                }
                print(f"  -> Chu kỳ {i}: KHÔNG nối lại trong {args.reconnect_timeout}s")
            cycles_log.append(rec)
    finally:
        client.disconnect()
        client.loop_stop()

    reconnected_count = sum(1 for c in cycles_log if c["reconnected"])
    summary = {
        "test_case_id": "TC-OOP33-04",
        "mac": mac,
        "cycles_requested": args.cycles,
        "reconnected_count": reconnected_count,
        "status": "PASSED" if reconnected_count == args.cycles else "FAILED",
        "cycles": cycles_log,
    }
    (out_dir / "wifi_flap.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if summary["status"] == "PASSED" else 1


class _SimpleWebSocketClient:
    """RFC 6455 WebSocket client tối giản chỉ dùng thư viện chuẩn Python (hỗ trợ ws:// và wss://)."""

    def __init__(
        self,
        url: str,
        *,
        cafile: str | None = None,
        insecure: bool = False,
        connect_timeout: float = 15.0,
    ) -> None:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("ws", "wss") or not parsed.hostname:
            raise ValueError(f"URL WebSocket không hợp lệ: {url!r}")
        use_tls = parsed.scheme == "wss"
        host = parsed.hostname
        port = parsed.port or (443 if use_tls else 80)
        path = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
        default_port = 443 if use_tls else 80
        host_header = host if port == default_port else f"{host}:{port}"

        raw_sock = socket.create_connection((host, port), timeout=connect_timeout)
        if use_tls:
            if insecure:
                ctx = ssl._create_unverified_context()
            else:
                ctx = ssl.create_default_context(cafile=cafile)
            self._sock: socket.socket = ctx.wrap_socket(raw_sock, server_hostname=host)
        else:
            self._sock = raw_sock

        self._buf = bytearray()
        self._closed = False
        self._handshake(host_header, path)

    def _handshake(self, host_header: str, path: str) -> None:
        sec_key = base64.b64encode(os.urandom(16)).decode("ascii")
        expected_accept = base64.b64encode(
            hashlib.sha1((sec_key + WS_MAGIC_GUID).encode("ascii")).digest()
        ).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host_header}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {sec_key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n"
        )
        self._sock.sendall(req.encode("ascii"))

        while b"\r\n\r\n" not in self._buf:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise ConnectionError("WebSocket đóng kết nối trước khi hoàn tất bắt tay HTTP 101.")
            self._buf.extend(chunk)
            if len(self._buf) > 65536:
                raise ConnectionError("Header bắt tay WebSocket vượt quá giới hạn.")

        sep_idx = self._buf.index(b"\r\n\r\n")
        header_bytes = bytes(self._buf[:sep_idx])
        del self._buf[: sep_idx + 4]

        lines = header_bytes.decode("iso-8859-1").split("\r\n")
        if not lines or " 101 " not in lines[0]:
            raise ConnectionError(f"Server từ chối nâng cấp WebSocket: {lines[0] if lines else 'empty'}")
        headers: dict[str, str] = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        if headers.get("sec-websocket-accept") != expected_accept:
            raise ConnectionError("Header Sec-WebSocket-Accept không khớp chuẩn RFC 6455.")

    def _recv_exact(self, n: int, deadline: float) -> bytes:
        while len(self._buf) < n:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Hết thời gian chờ khung WebSocket.")
            self._sock.settimeout(remaining)
            try:
                chunk = self._sock.recv(max(4096, n - len(self._buf)))
            except socket.timeout as exc:
                raise TimeoutError("Hết thời gian chờ khung WebSocket.") from exc
            if not chunk:
                raise EOFError("Kết nối WebSocket đã bị đóng.")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        mask_key = os.urandom(4)
        length = len(payload)
        header = bytearray([0x80 | (opcode & 0x0F)])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        self._sock.sendall(bytes(header) + masked)

    def send_text(self, text: str) -> None:
        self._send_frame(0x1, text.encode("utf-8"))

    def recv_text(self, timeout: float = 1.0) -> str | None:
        deadline = time.monotonic() + timeout
        fragments: list[bytes] = []
        reading_text = False
        while True:
            try:
                b0, b1 = self._recv_exact(2, deadline)
            except TimeoutError:
                return None

            fin = bool(b0 & 0x80)
            opcode = b0 & 0x0F
            masked = bool(b1 & 0x80)
            length = b1 & 0x7F
            if length == 126:
                (length,) = struct.unpack("!H", self._recv_exact(2, deadline))
            elif length == 127:
                (length,) = struct.unpack("!Q", self._recv_exact(8, deadline))
            mask_key = self._recv_exact(4, deadline) if masked else b""
            payload = self._recv_exact(length, deadline) if length else b""
            if masked:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))

            if opcode == 0x9:  # Ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:  # Pong
                continue
            if opcode == 0x8:  # Close
                self._closed = True
                raise EOFError("WebSocket nhận khung Close từ server.")
            if opcode == 0x1:  # Text
                fragments = [payload]
                reading_text = True
                if fin:
                    return b"".join(fragments).decode("utf-8", errors="replace")
            elif opcode == 0x0 and reading_text:  # Continuation
                fragments.append(payload)
                if fin:
                    return b"".join(fragments).decode("utf-8", errors="replace")

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            try:
                self._send_frame(0x8, b"")
            except OSError:
                pass
        try:
            self._sock.close()
        except OSError:
            pass


def evaluate_offline_watch(
    cycles_log: list[dict[str, Any]],
    *,
    cycles_requested: int,
    max_offline_sec: float,
) -> dict[str, Any]:
    detected_count = sum(1 for c in cycles_log if c.get("offline_detected"))
    within_limit_count = sum(
        1 for c in cycles_log if c.get("offline_detected") and c.get("within_v14_limit")
    )
    recovered_count = sum(1 for c in cycles_log if c.get("online_recovered"))
    measured = [
        c["offline_detected_sec"]
        for c in cycles_log
        if c.get("offline_detected") and isinstance(c.get("offline_detected_sec"), (int, float))
    ]
    passed = (
        len(cycles_log) == cycles_requested
        and all(
            c.get("offline_detected") and c.get("within_v14_limit") and c.get("online_recovered")
            for c in cycles_log
        )
    )
    return {
        "cycles_requested": cycles_requested,
        "max_offline_sec": max_offline_sec,
        "cycles_detected_offline": detected_count,
        "cycles_within_v14_limit": within_limit_count,
        "cycles_recovered_online": recovered_count,
        "min_offline_sec": min(measured) if measured else None,
        "max_measured_offline_sec": max(measured) if measured else None,
        "status": "PASSED" if passed else "FAILED",
    }


def cmd_offline_watch(args: argparse.Namespace) -> int:
    if args.cycles < 1:
        print("ERROR: --cycles phải >= 1.", file=sys.stderr)
        return 2
    if args.max_offline_sec <= 0:
        print("ERROR: --max-offline-sec phải > 0.", file=sys.stderr)
        return 2
    if args.offline_timeout < args.max_offline_sec:
        print("ERROR: --offline-timeout phải >= --max-offline-sec.", file=sys.stderr)
        return 2
    if args.online_timeout <= 0:
        print("ERROR: --online-timeout phải > 0.", file=sys.stderr)
        return 2

    use_ws = bool(args.ws_url)
    use_mqtt = bool(args.host)
    mac_filter = normalize_mac(args.mac) if args.mac else None

    jwt_token = ""
    if use_ws:
        jwt_token = os.environ.get("OOP68_JWT_TOKEN", "").strip()
        if not jwt_token:
            print("ERROR: Thiếu biến môi trường OOP68_JWT_TOKEN khi dùng --ws-url.", file=sys.stderr)
            return 2

    mqtt_pass = ""
    if use_mqtt:
        if not args.cafile or not args.user or not mac_filter:
            print("ERROR: Khi truyền --host cần truyền đủ --cafile, --user và --mac.", file=sys.stderr)
            return 2
        mqtt_pass = os.environ.get("OOP68_MQTT_PASS", "")
        if not mqtt_pass:
            print("ERROR: Thiếu biến môi trường OOP68_MQTT_PASS khi bật --host.", file=sys.stderr)
            return 2

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Theo dõi MQTT heartbeat tùy chọn để đối chiếu mốc heartbeat cuối & phục hồi sau cắm nguồn
    mqtt_client: mqtt.Client | None = None
    mqtt_lock = threading.Lock()
    mqtt_last_hb: dict[str, Any] = {}
    mqtt_hb_event = threading.Event()
    if use_mqtt and mac_filter:
        mqtt_connected = threading.Event()
        hb_topic = f"aquacare/nodes/{mac_filter}/heartbeat"

        def _on_mqtt_connect(client, userdata, flags, reason_code, properties):
            rc_val = reason_code.value if hasattr(reason_code, "value") else int(reason_code)
            if rc_val == 0:
                client.subscribe(hb_topic, qos=0)
                mqtt_connected.set()

        def _on_mqtt_message(client, userdata, msg):
            raw = msg.payload.decode("utf-8", errors="replace")
            _, _, parsed = validate_heartbeat_payload(raw)
            with mqtt_lock:
                mqtt_last_hb["received_at"] = now_iso()
                mqtt_last_hb["mono"] = time.monotonic()
                mqtt_last_hb["payload"] = parsed or raw
            mqtt_hb_event.set()

        mqtt_client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv311)
        mqtt_client.username_pw_set(args.user, mqtt_pass)
        mqtt_client.tls_set(ca_certs=str(args.cafile), tls_version=ssl.PROTOCOL_TLS_CLIENT)
        mqtt_client.tls_insecure_set(False)
        mqtt_client.on_connect = _on_mqtt_connect
        mqtt_client.on_message = _on_mqtt_message
        mqtt_client.connect(args.host, args.port, keepalive=60)
        mqtt_client.loop_start()
        if not mqtt_connected.wait(15.0):
            mqtt_client.loop_stop()
            print("ERROR: Không kết nối được broker MQTTS để đối chiếu heartbeat.", file=sys.stderr)
            return 1

    # Theo dõi WebSocket /ws/v1/ponds/{pondId}/live tự động (nếu truyền --ws-url)
    ws_client: _SimpleWebSocketClient | None = None
    ws_stop = threading.Event()
    ws_lock = threading.Lock()
    ws_state: dict[str, Any] = {"latest": None, "error": None}
    ws_offline_ev = threading.Event()
    ws_online_ev = threading.Event()
    ws_initial_ev = threading.Event()
    ws_thread: threading.Thread | None = None

    if use_ws:
        if args.ws_insecure:
            print("CẢNH BÁO: Đang tắt kiểm chứng chỉ TLS cho WebSocket (--ws-insecure).", file=sys.stderr)
        try:
            ws_client = _SimpleWebSocketClient(
                args.ws_url, cafile=args.ws_cafile, insecure=args.ws_insecure, connect_timeout=15.0
            )
            ws_client.send_text(json.dumps({"type": "auth", "token": jwt_token}))
        except Exception as exc:  # noqa: BLE001
            if mqtt_client is not None:
                mqtt_client.disconnect()
                mqtt_client.loop_stop()
            print(f"ERROR: Không kết nối được WebSocket {args.ws_url}: {exc}", file=sys.stderr)
            return 1

        def _ws_reader() -> None:
            assert ws_client is not None
            while not ws_stop.is_set():
                try:
                    raw_msg = ws_client.recv_text(timeout=1.0)
                except EOFError as exc:
                    if not ws_stop.is_set():
                        with ws_lock:
                            ws_state["error"] = str(exc)
                    break
                except Exception as exc:  # noqa: BLE001
                    if not ws_stop.is_set():
                        with ws_lock:
                            ws_state["error"] = str(exc)
                    break
                if raw_msg is None:
                    continue
                try:
                    data = json.loads(raw_msg)
                except json.JSONDecodeError:
                    continue
                if not isinstance(data, dict) or data.get("type") != "device_status":
                    continue
                msg_mac = normalize_mac(str(data.get("deviceMac") or ""))
                if mac_filter and msg_mac and msg_mac != mac_filter:
                    continue
                ts_mono = time.monotonic()
                ts_wall = now_iso()
                status_str = str(data.get("status") or "").upper()
                is_online = bool(data.get("online")) and status_str == "ONLINE"
                is_offline = (status_str == "OFFLINE") or (data.get("online") is False and status_str != "UNBOUND")
                snap = {
                    "received_at": ts_wall,
                    "mono": ts_mono,
                    "status": status_str,
                    "online": bool(data.get("online")),
                    "deviceMac": data.get("deviceMac"),
                    "lastHeartbeatAt": data.get("lastHeartbeatAt"),
                    "statusChangedAt": data.get("statusChangedAt"),
                }
                with ws_lock:
                    ws_state["latest"] = snap
                ws_initial_ev.set()
                print(
                    f"[WS {ts_wall}] device_status status={status_str} online={data.get('online')} "
                    f"lastHeartbeatAt={data.get('lastHeartbeatAt')}"
                )
                if is_offline:
                    ws_offline_ev.set()
                if is_online:
                    ws_online_ev.set()

        ws_thread = threading.Thread(target=_ws_reader, daemon=True)
        ws_thread.start()
        if not ws_initial_ev.wait(15.0):
            with ws_lock:
                err_txt = ws_state["error"]
            print(
                f"CẢNH BÁO: Chưa nhận được ảnh chụp device_status ban đầu trong 15s (ws_error={err_txt}).",
                file=sys.stderr,
            )

    started_at = now_iso()
    cycles_log: list[dict[str, Any]] = []
    try:
        for i in range(1, args.cycles + 1):
            if use_ws:
                input(
                    f"[Chu kỳ {i}/{args.cycles}] Xác nhận bo đang ONLINE trên Web, "
                    "RÚT NGUỒN USB/adapter 1 (KHÔNG nối tải) rồi nhấn Enter ngay lập tức..."
                )
                t_unplug_iso = now_iso()
                t_unplug_mono = time.monotonic()
                with mqtt_lock:
                    hb_before = dict(mqtt_last_hb) if mqtt_last_hb else None
                with ws_lock:
                    ws_before = dict(ws_state["latest"]) if ws_state["latest"] else None
                ws_offline_ev.clear()
                print(f"  -> Đang chờ sự kiện device_status=OFFLINE (ngưỡng V-14 <= {args.max_offline_sec}s, timeout {args.offline_timeout}s)...")
                deadline = t_unplug_mono + args.offline_timeout
                got_offline = False
                while time.monotonic() < deadline:
                    if ws_offline_ev.wait(timeout=0.5):
                        got_offline = True
                        break
                    with ws_lock:
                        if ws_state["error"]:
                            print(f"  -> Lỗi WebSocket trong lúc chờ Offline: {ws_state['error']}", file=sys.stderr)
                            break

                with ws_lock:
                    ws_after_off = dict(ws_state["latest"]) if ws_state["latest"] else None
                if got_offline and ws_after_off:
                    offline_sec = round(ws_after_off["mono"] - t_unplug_mono, 3)
                    within_limit = offline_sec <= args.max_offline_sec
                    offline_at = ws_after_off["received_at"]
                    print(
                        f"  -> Chu kỳ {i}: Phát hiện OFFLINE sau {offline_sec}s "
                        f"({'ĐẠT' if within_limit else 'QUÁ NGƯỠNG'} <= {args.max_offline_sec}s)"
                    )
                else:
                    offline_sec = None
                    within_limit = False
                    offline_at = None
                    print(f"  -> Chu kỳ {i}: KHÔNG nhận được OFFLINE trong {args.offline_timeout}s")

                ws_online_ev.clear()
                mqtt_hb_event.clear()
                input(f"[Chu kỳ {i}/{args.cycles}] CẮM LẠI nguồn USB/adapter 1 rồi nhấn Enter để chờ bo quay lại ONLINE...")
                t_replug_iso = now_iso()
                t_replug_mono = time.monotonic()
                got_online = ws_online_ev.wait(timeout=args.online_timeout)
                with ws_lock:
                    ws_after_on = dict(ws_state["latest"]) if ws_state["latest"] else None
                if got_online and ws_after_on:
                    online_sec = round(max(0.0, ws_after_on["mono"] - t_replug_mono), 3)
                    online_at = ws_after_on["received_at"]
                    print(f"  -> Chu kỳ {i}: Đã quay lại ONLINE sau {online_sec}s")
                else:
                    online_sec = None
                    online_at = None
                    print(f"  -> Chu kỳ {i}: KHÔNG quay lại ONLINE trong {args.online_timeout}s")

                cycles_log.append(
                    {
                        "cycle": i,
                        "unplugged_at": t_unplug_iso,
                        "last_heartbeat_at": (
                            hb_before["received_at"]
                            if hb_before
                            else (ws_before.get("lastHeartbeatAt") if ws_before else None)
                        ),
                        "offline_detected": got_offline,
                        "offline_at": offline_at,
                        "offline_detected_sec": offline_sec,
                        "within_v14_limit": within_limit,
                        "replugged_at": t_replug_iso,
                        "online_recovered": got_online,
                        "online_recovered_at": online_at,
                        "online_recovered_sec": online_sec,
                        "ws_offline_status": (
                            {k: v for k, v in ws_after_off.items() if k != "mono"} if ws_after_off else None
                        ),
                    }
                )
            else:
                input(
                    f"[Chu kỳ {i}/{args.cycles}] Xác nhận Web đang hiện Online, "
                    "RÚT NGUỒN USB/adapter 1 (KHÔNG nối tải) rồi nhấn Enter ngay lập tức..."
                )
                t_unplug_iso = now_iso()
                t_unplug_mono = time.monotonic()
                with mqtt_lock:
                    hb_before = dict(mqtt_last_hb) if mqtt_last_hb else None
                input(f"[Chu kỳ {i}/{args.cycles}] Quan sát giao diện Web AO-A và nhấn Enter NGAY KHI Web chuyển sang Offline...")
                t_offline_iso = now_iso()
                t_offline_mono = time.monotonic()
                offline_sec = round(t_offline_mono - t_unplug_mono, 3)
                within_limit = offline_sec <= args.max_offline_sec
                print(
                    f"  -> Chu kỳ {i}: Web báo Offline sau {offline_sec}s "
                    f"({'ĐẠT' if within_limit else 'QUÁ NGƯỠNG'} <= {args.max_offline_sec}s)"
                )

                mqtt_hb_event.clear()
                input(f"[Chu kỳ {i}/{args.cycles}] CẮM LẠI nguồn USB/adapter 1 rồi nhấn Enter để chờ Online...")
                t_replug_iso = now_iso()
                t_replug_mono = time.monotonic()
                if use_mqtt:
                    got_online = mqtt_hb_event.wait(timeout=args.online_timeout)
                    with mqtt_lock:
                        hb_after = dict(mqtt_last_hb) if mqtt_last_hb else None
                    online_sec = (
                        round(max(0.0, hb_after["mono"] - t_replug_mono), 3) if (got_online and hb_after) else None
                    )
                    online_at = hb_after["received_at"] if (got_online and hb_after) else None
                else:
                    input(f"[Chu kỳ {i}/{args.cycles}] Nhấn Enter khi Web đã quay lại trạng thái Online...")
                    got_online = True
                    online_at = now_iso()
                    online_sec = round(time.monotonic() - t_replug_mono, 3)
                print(f"  -> Chu kỳ {i}: Quay lại Online={'OK' if got_online else 'TIMEOUT'} ({online_sec}s)")

                cycles_log.append(
                    {
                        "cycle": i,
                        "unplugged_at": t_unplug_iso,
                        "last_heartbeat_at": hb_before["received_at"] if hb_before else None,
                        "offline_detected": True,
                        "offline_at": t_offline_iso,
                        "offline_detected_sec": offline_sec,
                        "within_v14_limit": within_limit,
                        "replugged_at": t_replug_iso,
                        "online_recovered": got_online,
                        "online_recovered_at": online_at,
                        "online_recovered_sec": online_sec,
                    }
                )
    finally:
        ws_stop.set()
        if ws_client is not None:
            ws_client.close()
        if ws_thread is not None:
            ws_thread.join(timeout=2.0)
        if mqtt_client is not None:
            mqtt_client.disconnect()
            mqtt_client.loop_stop()

    finished_at = now_iso()
    metrics = evaluate_offline_watch(
        cycles_log,
        cycles_requested=args.cycles,
        max_offline_sec=args.max_offline_sec,
    )
    summary = {
        "test_case_id": "TC-DEV-04.02",
        "mode": "websocket" if use_ws else "manual",
        "mqtt_correlated": use_mqtt,
        "mac": mac_filter,
        "started_at": started_at,
        "finished_at": finished_at,
        **metrics,
        "cycles": cycles_log,
    }
    (out_dir / "offline_watch.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        f"Summary: {summary['status']} | within_v14={summary['cycles_within_v14_limit']}/{summary['cycles_requested']} "
        f"max={summary['max_measured_offline_sec']}s (limit<={summary['max_offline_sec']}s)"
    )
    return 0 if summary["status"] == "PASSED" else 1


def cmd_check_portal(args: argparse.Namespace) -> int:
    portal_pass = os.environ.get("OOP68_PORTAL_PASS", "")
    if not portal_pass:
        print("ERROR: Thiếu biến môi trường OOP68_PORTAL_PASS.", file=sys.stderr)
        return 2

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    pwd_mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
    pwd_mgr.add_password(None, args.url, "admin", portal_pass)
    opener = urllib.request.build_opener(urllib.request.HTTPDigestAuthHandler(pwd_mgr))

    with opener.open(args.url, timeout=10) as resp:
        status_code = resp.status
        cache_control = resp.headers.get("Cache-Control", "")
        body = resp.read().decode("utf-8", errors="replace")

    data = json.loads(body)
    leaked_secret = portal_pass in body or any(k.lower().endswith("pass") for k in data.keys())
    ssid_ok = (args.expected_ssid is None) or (data.get("wifiSsid") == args.expected_ssid)
    no_store_ok = "no-store" in cache_control.lower()
    passed = status_code == 200 and ssid_ok and no_store_ok and (not leaked_secret)

    report = {
        "test_case_id": "TC-OOP33-05",
        "checked_at": now_iso(),
        "url": args.url,
        "http_status": status_code,
        "cache_control": cache_control,
        "expected_ssid": args.expected_ssid,
        "ssid_matched": ssid_ok,
        "no_store_header": no_store_ok,
        "secret_leaked": leaked_secret,
        "status": "PASSED" if passed else "FAILED",
        "api_status": data,
    }
    (out_dir / "portal_check.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Portal check: {report['status']} | ssid={data.get('wifiSsid')} mqttConnected={data.get('mqttConnected')}")
    return 0 if passed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Công cụ kiểm chứng phần cứng ESP32-S3 cho OOP-68.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("heartbeat-watch", help="Theo dõi heartbeat 10 phút (TC-OOP33-02)")
    p1.add_argument("--host", required=True)
    p1.add_argument("--port", type=int, default=8883)
    p1.add_argument("--cafile", required=True)
    p1.add_argument("--user", required=True)
    p1.add_argument("--mac", required=True)
    p1.add_argument("--duration", type=int, default=600, help="Thời lượng theo dõi tính bằng giây (mặc định 600s)")
    p1.add_argument("--min-interval", type=float, default=15.0, help="Ngưỡng dưới delta giữa 2 heartbeat (mặc định 15.0s)")
    p1.add_argument("--max-interval", type=float, default=30.0, help="Ngưỡng trên delta giữa 2 heartbeat (mặc định 30.0s)")
    p1.add_argument(
        "--min-messages",
        type=int,
        default=None,
        help="Số bản tin tối thiểu bắt buộc; mặc định tự tính floor(duration / max-interval) - 1 (= 19 cho 600s)",
    )
    p1.add_argument("--expected-fw-version", default=None, help="Phiên bản fwVersion kỳ vọng (tùy chọn, ví dụ esp32-0.1.0)")
    p1.add_argument("--out", required=True)

    p2 = sub.add_parser("wifi-flap", help="Đo 5 lần tắt/bật WiFi (TC-OOP33-04)")
    p2.add_argument("--host", required=True)
    p2.add_argument("--port", type=int, default=8883)
    p2.add_argument("--cafile", required=True)
    p2.add_argument("--user", required=True)
    p2.add_argument("--mac", required=True)
    p2.add_argument("--cycles", type=int, default=5)
    p2.add_argument("--reconnect-timeout", type=int, default=120)
    p2.add_argument("--out", required=True)

    p3 = sub.add_parser("offline-watch", help="Đo 3 lần rút nguồn bo thật tới khi báo Offline <= 95s (TC-DEV-04.02, V-14)")
    p3.add_argument(
        "--ws-url",
        default=None,
        help="URL WebSocket live của ao (vd wss://localhost:8443/ws/v1/ponds/<POND_ID>/live); JWT lấy từ OOP68_JWT_TOKEN",
    )
    p3.add_argument("--ws-cafile", default=None, help="Tệp CA PEM để xác minh TLS cho --ws-url (tùy chọn)")
    p3.add_argument("--ws-insecure", action="store_true", help="Bỏ xác minh TLS cho WebSocket (chỉ dùng cho dev tự ký)")
    p3.add_argument("--host", default=None, help="MQTT broker host để đối chiếu heartbeat cuối & phục hồi (tùy chọn)")
    p3.add_argument("--port", type=int, default=8883)
    p3.add_argument("--cafile", default=None, help="Tệp CA PEM cho MQTTS khi truyền --host")
    p3.add_argument("--user", default=None, help="Tài khoản giám sát MQTT khi truyền --host")
    p3.add_argument("--mac", default=None, help="Địa chỉ MAC 12-hex của bo để lọc/đối chiếu")
    p3.add_argument("--cycles", type=int, default=3, help="Số lần rút nguồn đo Offline (mặc định 3)")
    p3.add_argument("--max-offline-sec", type=float, default=95.0, help="Ngưỡng tối đa báo Offline theo V-14 (mặc định 95.0s)")
    p3.add_argument("--offline-timeout", type=float, default=120.0, help="Thời gian chờ tối đa trạng thái Offline (giây)")
    p3.add_argument("--online-timeout", type=float, default=120.0, help="Thời gian chờ tối đa bo quay lại Online (giây)")
    p3.add_argument("--out", required=True)

    p4 = sub.add_parser("check-portal", help="Kiểm tra /api/status sau khi đổi WiFi (TC-OOP33-05)")
    p4.add_argument("--url", required=True)
    p4.add_argument("--expected-ssid", default=None)
    p4.add_argument("--out", required=True)

    args = ap.parse_args()
    if args.cmd == "heartbeat-watch":
        return cmd_heartbeat_watch(args)
    if args.cmd == "wifi-flap":
        return cmd_wifi_flap(args)
    if args.cmd == "offline-watch":
        return cmd_offline_watch(args)
    if args.cmd == "check-portal":
        return cmd_check_portal(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
