#!/usr/bin/env python3
"""Công cụ hỗ trợ kiểm chứng tự động trên bo ESP32-S3 thật cho OOP-68.

Các lệnh con:
  - heartbeat-watch : Theo dõi heartbeat 10 phút (600s), kiểm khoảng 15..30s & contracts/asyncapi.yaml (TC-OOP33-02)
  - wifi-flap       : Ghi nhận 5 lần mất/có lại heartbeat khi tắt bật WiFi và tính thời gian từng lần (TC-OOP33-04)
  - check-portal    : Kiểm tra GET /api/status sau khi đổi WiFi, xác nhận không rò rỉ mật khẩu (TC-OOP33-05)

Bảo mật: mật khẩu lấy từ biến môi trường (`OOP68_MQTT_PASS`, `OOP68_PORTAL_PASS`),
KHÔNG nhận qua tham số dòng lệnh và KHÔNG bao giờ ghi vào tệp bằng chứng.
"""

from __future__ import annotations

import argparse
import json
import os
import ssl
import sys
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt

VN_TZ = timezone(timedelta(hours=7))


def now_iso() -> str:
    return datetime.now(VN_TZ).isoformat(timespec="milliseconds")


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


def cmd_heartbeat_watch(args: argparse.Namespace) -> int:
    password = os.environ.get("OOP68_MQTT_PASS", "")
    if not password:
        print("ERROR: Thiếu biến môi trường OOP68_MQTT_PASS.", file=sys.stderr)
        return 2

    mac = args.mac.replace(":", "").upper()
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
            print(f"[{ts_wall}] #{len(events)} delta={delta}s valid={valid} payload={raw}")

    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv311)
    client.username_pw_set(args.user, password)
    client.tls_set(ca_certs=str(args.cafile), tls_version=ssl.PROTOCOL_TLS_CLIENT)
    client.tls_insecure_set(False)
    client.on_connect = on_connect
    client.on_message = on_message

    started = now_iso()
    client.connect(args.host, args.port, keepalive=60)
    client.loop_start()
    if not connected.wait(15.0):
        client.loop_stop()
        print("ERROR: Không kết nối được broker MQTTS.", file=sys.stderr)
        return 1

    try:
        end_at = time.monotonic() + args.duration
        while time.monotonic() < end_at:
            time.sleep(0.5)
    finally:
        client.disconnect()
        client.loop_stop()

    finished = now_iso()
    deltas = [e["delta_sec"] for e in events if e["delta_sec"] is not None]
    out_of_range = [e for e in events if e["delta_sec"] is not None and not (15.0 <= e["delta_sec"] <= 30.0)]
    invalid_schema = [e for e in events if not e["schema_valid"]]
    non_monotonic_uptime = []
    for prev, cur in zip(events, events[1:]):
        if isinstance(prev["payload"], dict) and isinstance(cur["payload"], dict):
            if cur["payload"].get("uptimeSec", 0) < prev["payload"].get("uptimeSec", 0):
                non_monotonic_uptime.append((prev["index"], cur["index"]))

    passed = (
        len(events) >= 2
        and len(out_of_range) == 0
        and len(invalid_schema) == 0
        and len(non_monotonic_uptime) == 0
    )
    sanitized_events = [{k: v for k, v in e.items() if k != "mono"} for e in events]
    summary = {
        "test_case_id": "TC-OOP33-02",
        "mac": mac,
        "topic": topic,
        "duration_requested_sec": args.duration,
        "started_at": started,
        "finished_at": finished,
        "total_messages": len(events),
        "min_delta_sec": min(deltas) if deltas else None,
        "max_delta_sec": max(deltas) if deltas else None,
        "out_of_range_count": len(out_of_range),
        "invalid_schema_count": len(invalid_schema),
        "non_monotonic_uptime_pairs": non_monotonic_uptime,
        "status": "PASSED" if passed else "FAILED",
        "events": sanitized_events,
    }
    (out_dir / "heartbeat_watch.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Summary: {summary['status']} | total={len(events)} min={summary['min_delta_sec']}s max={summary['max_delta_sec']}s")
    return 0 if passed else 1


def cmd_wifi_flap(args: argparse.Namespace) -> int:
    password = os.environ.get("OOP68_MQTT_PASS", "")
    if not password:
        print("ERROR: Thiếu biến môi trường OOP68_MQTT_PASS.", file=sys.stderr)
        return 2

    mac = args.mac.replace(":", "").upper()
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
    p1.add_argument("--duration", type=int, default=600)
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

    p3 = sub.add_parser("check-portal", help="Kiểm tra /api/status sau khi đổi WiFi (TC-OOP33-05)")
    p3.add_argument("--url", required=True)
    p3.add_argument("--expected-ssid", default=None)
    p3.add_argument("--out", required=True)

    args = ap.parse_args()
    if args.cmd == "heartbeat-watch":
        return cmd_heartbeat_watch(args)
    if args.cmd == "wifi-flap":
        return cmd_wifi_flap(args)
    if args.cmd == "check-portal":
        return cmd_check_portal(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
