"""Bộ giả lập bo mạch AquaCare (OOP-6).

Gửi telemetry và heartbeat lên Mosquitto đúng hợp đồng contracts/asyncapi.yaml
(MqttTelemetry, MqttHeartbeat), để backend không phải chờ bo mạch thật.

Ví dụ:
    python simulator.py --mac A1B2C3D4E5F6 --password <mật khẩu>
    python simulator.py --mac A1B2C3D4E5F6 --ph 5.5 --drop 60
"""

import argparse
import json
import logging
import math
import os
import random
import re
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

FW_VERSION = "sim-0.1.0"

# Kênh (SensorChannel trong asyncapi.yaml): giá trị nền, biên độ dao động mỗi mẫu, min, max, số chữ số thập phân
CHANNELS = {
    "PH": (7.2, 0.05, 0.0, 14.0, 2),
    "TDS": (350.0, 5.0, 0.0, 2000.0, 0),
    "TEMP": (28.0, 0.1, 0.0, 50.0, 1),
    "LEVEL": (80.0, 0.5, 0.0, 100.0, 1),
}

# Mã CONNACK (MQTT 5) cho sai tài khoản / không được phép: thử lại vô ích nên dừng hẳn.
AUTH_FAILURES = {134, 135}

# Số giây chờ broker xác nhận (PUBACK) các telemetry QoS 1 còn dở trước khi thoát.
ACK_TIMEOUT = 10

# seq tiếp theo của từng MAC, giữ giữa các lần chạy để không trùng khóa lũy đẳng {mac}:{seq}:{kênh} của svc-iot-device.
STATE_DIR = Path(__file__).resolve().parent / ".state"

log = logging.getLogger("node-simulator")


def mac_arg(value):
    value = value.upper().replace(":", "").replace("-", "")
    if not re.fullmatch(r"[0-9A-F]{12}", value):
        raise argparse.ArgumentTypeError("MAC phải gồm 12 ký tự hex, ví dụ A1B2C3D4E5F6")
    return value


def heartbeat_arg(value):
    value = float(value)
    if not 15 <= value <= 30:
        raise argparse.ArgumentTypeError("chu kỳ heartbeat phải trong khoảng 15–30 giây (asyncapi.yaml)")
    return value


def positive_arg(value):
    value = finite_arg(value)
    if value <= 0:
        raise argparse.ArgumentTypeError("phải lớn hơn 0")
    return value


def finite_arg(value):
    value = float(value)
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError("phải là số hữu hạn (không nhận nan, inf, -inf)")
    return value


def load_seq(mac):
    """seq lần trước dừng ở đâu thì chạy tiếp từ đó; lần đầu trên máy này lấy Unix time."""
    try:
        return int((STATE_DIR / f"{mac}.seq").read_text())
    except (FileNotFoundError, ValueError):
        return int(time.time())


def save_seq(mac, seq):
    STATE_DIR.mkdir(exist_ok=True)
    tmp = STATE_DIR / f"{mac}.seq.tmp"
    tmp.write_text(str(seq))
    os.replace(tmp, STATE_DIR / f"{mac}.seq")  # ghi nguyên tử: bị kill giữa chừng vẫn còn file cũ hoặc file mới, không hỏng


def encode(payload):
    return json.dumps(payload, allow_nan=False)  # NaN/Infinity không phải JSON hợp lệ: báo lỗi thay vì gửi bản tin sai schema


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Sensors:
    """Số đo dao động quanh giá trị nền; kênh bị ép thì luôn trả đúng giá trị ép."""

    def __init__(self, forced):
        self.forced = forced
        self.values = {code: spec[0] for code, spec in CHANNELS.items()}

    def read(self):
        readings = {}
        for code, (base, step, low, high, digits) in CHANNELS.items():
            if code in self.forced:
                readings[code] = self.forced[code]
                continue
            value = self.values[code] + random.uniform(-step, step) + (base - self.values[code]) * 0.1
            self.values[code] = min(high, max(low, value))
            readings[code] = round(self.values[code], digits)
        return readings


def telemetry_payload(seq, readings):
    return {"seq": seq, "recordedAt": now_iso(), "readings": readings}


def heartbeat_payload(uptime_sec):
    return {"uptimeSec": uptime_sec, "fwVersion": FW_VERSION, "rssi": random.randint(-75, -45)}


def parse_args(argv):
    p = argparse.ArgumentParser(description="Giả lập bo mạch AquaCare gửi telemetry/heartbeat qua MQTT.")
    p.add_argument("--mac", required=True, type=mac_arg, help="MAC của bo mạch, ví dụ A1B2C3D4E5F6")
    p.add_argument("--host", default="localhost")
    p.add_argument("--port", type=int, default=1883)
    p.add_argument("--username", help="mặc định là MAC (ACL của Mosquitto dựa vào username)")
    p.add_argument("--password", default=os.environ.get("MQTT_PASSWORD"), help="mặc định lấy từ biến môi trường MQTT_PASSWORD")
    p.add_argument("--interval", type=positive_arg, default=5.0, help="chu kỳ gửi telemetry, giây (mặc định 5)")
    p.add_argument("--heartbeat", type=heartbeat_arg, default=20.0, help="chu kỳ heartbeat, 15–30 giây (mặc định 20)")
    for code in CHANNELS:
        p.add_argument(f"--{code.lower()}", type=finite_arg, help=f"ép kênh {code} luôn bằng giá trị này")
    p.add_argument("--drop", type=positive_arg, help="giả mất mạng trong N giây (ngừng gửi cả telemetry lẫn heartbeat)")
    p.add_argument("--drop-after", type=finite_arg, default=30.0, help="bắt đầu mất mạng sau N giây chạy (mặc định 30)")
    p.add_argument("--count", type=int, default=0, help="gửi đủ N telemetry được broker xác nhận rồi dừng; thiếu thì thoát mã 2 (mặc định 0 = chạy mãi)")
    p.add_argument("--seq-start", type=int, help="seq đầu tiên (mặc định chạy tiếp seq lần trước của MAC này)")
    args = p.parse_args(argv)
    if not args.password:
        p.error("thiếu mật khẩu: dùng --password hoặc biến môi trường MQTT_PASSWORD")
    return args


def run(args):
    username = args.username or args.mac
    topic_telemetry = f"aquacare/nodes/{args.mac}/telemetry"
    topic_heartbeat = f"aquacare/nodes/{args.mac}/heartbeat"
    forced = {code: getattr(args, code.lower()) for code in CHANNELS if getattr(args, code.lower()) is not None}
    sensors = Sensors(forced)
    stop = threading.Event()
    state = {"offline": False, "auth_failed": False}

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-{args.mac}", protocol=mqtt.MQTTv5)
    client.username_pw_set(username, args.password)
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    def on_connect(c, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("Broker từ chối kết nối: %s", reason_code)
            if reason_code.value in AUTH_FAILURES:
                state["auth_failed"] = True
                stop.set()
                c.disconnect()
            return
        log.info("Đã kết nối %s:%s với username %s", args.host, args.port, username)

    def on_disconnect(c, userdata, flags, reason_code, properties):
        if not state["offline"] and not stop.is_set():
            log.warning("Mất kết nối broker (%s), đang tự kết nối lại...", reason_code)

    rejected_mids = set()  # mid của telemetry bị broker từ chối trong PUBACK (ví dụ ACL: Not authorized)

    def on_publish(c, userdata, mid, reason_code, properties):
        # paho gọi hàm này trước khi đánh dấu bản tin là đã publish, nên collect_acks luôn thấy mã từ chối
        if reason_code.is_failure:
            rejected_mids.add(mid)
            log.error("Broker từ chối telemetry mid=%s: %s", mid, reason_code)

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_publish = on_publish

    def go_online():
        client.connect_async(args.host, args.port, keepalive=60)
        client.loop_start()  # luồng nền tự kết nối lại khi broker sập rồi lên lại

    seq = args.seq_start if args.seq_start is not None else load_seq(args.mac)
    generated = published = acked = rejected = 0
    pending = []  # telemetry QoS 1 đã publish, chưa có PUBACK

    def collect_acks():
        nonlocal acked, rejected, pending
        still = []
        for info in pending:
            if not info.is_published():
                still.append(info)
            elif info.mid in rejected_mids:
                rejected_mids.discard(info.mid)
                rejected += 1
            else:
                acked += 1
        pending = still

    start = time.monotonic()
    next_telemetry = next_heartbeat = start
    drop_at = start + args.drop_after if args.drop else None
    drop_until = None

    log.info("Giả lập MAC %s: telemetry mỗi %ss, heartbeat mỗi %ss, ép %s", args.mac, args.interval, args.heartbeat, forced or "không")
    go_online()
    try:
        while not stop.is_set():
            now = time.monotonic()

            if drop_at is not None and now >= drop_at:
                log.warning("Giả mất mạng %ss: ngắt kết nối, ngừng gửi", args.drop)
                state["offline"] = True
                client.disconnect()
                client.loop_stop()
                drop_at, drop_until = None, now + args.drop
            if drop_until is not None and now >= drop_until:
                log.info("Hết giả mất mạng, kết nối lại")
                state["offline"] = False
                drop_until = None
                go_online()

            if now >= next_telemetry:
                payload = telemetry_payload(seq, sensors.read())
                save_seq(args.mac, seq + 1)  # lưu trước khi phát: bị dừng đột ngột (SIGTERM/kill) cũng không dùng lại seq này
                generated += 1
                if state["offline"]:
                    log.info("Bỏ telemetry seq=%s (đang giả mất mạng)", seq)
                else:
                    info = client.publish(topic_telemetry, encode(payload), qos=1)
                    if info.rc == mqtt.MQTT_ERR_NO_CONN:
                        info.rc = mqtt.MQTT_ERR_SUCCESS  # chưa kết nối: paho giữ bản tin QoS 1 trong hàng đợi, gửi khi kết nối lại
                    pending.append(info)
                    published += 1
                    log.info("telemetry seq=%s %s", seq, payload["readings"])
                seq += 1
                next_telemetry += args.interval
                if args.count and published >= args.count:
                    break

            if now >= next_heartbeat:
                if not state["offline"]:
                    client.publish(topic_heartbeat, encode(heartbeat_payload(int(now - start))), qos=0)
                    log.info("heartbeat")
                next_heartbeat += args.heartbeat

            collect_acks()
            wake = min(t for t in (next_telemetry, next_heartbeat, drop_at, drop_until) if t is not None)
            stop.wait(max(0.0, wake - time.monotonic()))
    except KeyboardInterrupt:
        log.info("Dừng giả lập")

    deadline = time.monotonic() + ACK_TIMEOUT
    while not state["auth_failed"] and time.monotonic() < deadline:
        collect_acks()
        if not pending:
            break
        time.sleep(0.05)
    stop.set()
    client.disconnect()
    client.loop_stop()

    log.info("Telemetry: sinh %d, bỏ do giả mất mạng %d, publish %d, broker xác nhận %d, broker từ chối %d",
             generated, generated - published, published, acked, rejected)
    if state["auth_failed"]:
        return 1
    if args.count and acked < args.count:
        log.error("Chỉ %d/%d telemetry được broker xác nhận trong %ss", acked, args.count, ACK_TIMEOUT)
        return 2
    return 0


def main(argv=None):
    sys.stderr.reconfigure(encoding="utf-8")  # log tiếng Việt không bị lỗi khi chuyển hướng ra file trên Windows
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sys.exit(run(parse_args(argv)))


if __name__ == "__main__":
    main()
