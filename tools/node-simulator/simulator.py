"""Bộ giả lập bo mạch AquaCare qua MQTT và MQTTS (OOP-6, S3-13, S3-14)."""

import argparse
import json
import logging
import math
import os
import random
import re
import ssl
import sys
import time
from collections import deque
from datetime import UTC, datetime
from pathlib import Path
from queue import Empty, Queue
from threading import Event

import paho.mqtt.client as mqtt
from node import Node

FW_VERSION = "sim-0.2.0"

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
        raise argparse.ArgumentTypeError(
            "MAC phải gồm 12 ký tự hex, ví dụ A1B2C3D4E5F6"
        )
    return value


def heartbeat_arg(value):
    value = float(value)
    if not 15 <= value <= 30:
        raise argparse.ArgumentTypeError(
            "chu kỳ heartbeat phải trong khoảng 15–30 giây (asyncapi.yaml)"
        )
    return value


def positive_arg(value):
    value = finite_arg(value)
    if value <= 0:
        raise argparse.ArgumentTypeError("phải lớn hơn 0")
    return value


def finite_arg(value):
    value = float(value)
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError(
            "phải là số hữu hạn (không nhận nan, inf, -inf)"
        )
    return value


def ca_cert_arg(value):
    path = Path(value)
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"không tìm thấy file chứng chỉ CA: {value}")
    return path


def build_ssl_context(ca_cert=None):
    """Dùng CA chỉ định hoặc kho CA hệ thống và kiểm tra hostname của broker."""
    context = ssl.create_default_context(cafile=ca_cert)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def encode(payload):
    return json.dumps(
        payload, allow_nan=False
    )  # NaN/Infinity không phải JSON hợp lệ: báo lỗi thay vì gửi bản tin sai schema


def now_iso():
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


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
            value = (
                self.values[code]
                + random.uniform(-step, step)
                + (base - self.values[code]) * 0.1
            )
            self.values[code] = min(high, max(low, value))
            readings[code] = round(self.values[code], digits)
        return readings


def heartbeat_payload(uptime_sec):
    return {
        "uptimeSec": uptime_sec,
        "fwVersion": FW_VERSION,
        "rssi": random.randint(-75, -45),
    }


def parse_args(argv):
    p = argparse.ArgumentParser(
        description="Giả lập bo mạch AquaCare gửi telemetry/heartbeat qua MQTT/MQTTS."
    )
    p.add_argument(
        "--mac", required=True, type=mac_arg, help="MAC của bo mạch, ví dụ A1B2C3D4E5F6"
    )
    p.add_argument("--host", default="localhost")
    p.add_argument("--port", type=int, default=1883)
    p.add_argument(
        "--tls", action="store_true", help="bật TLS (tự bật với cổng 8883 hoặc --ca-cert)"
    )
    p.add_argument(
        "--ca-cert", type=ca_cert_arg, help="file CA PEM (mặc định dùng CA hệ thống)"
    )
    p.add_argument(
        "--username", help="mặc định là MAC (ACL của Mosquitto dựa vào username)"
    )
    p.add_argument(
        "--password",
        default=os.environ.get("MQTT_PASSWORD"),
        help="mặc định lấy từ biến môi trường MQTT_PASSWORD",
    )
    p.add_argument(
        "--interval",
        type=positive_arg,
        default=5.0,
        help="chu kỳ gửi telemetry, giây (mặc định 5)",
    )
    p.add_argument(
        "--heartbeat",
        type=heartbeat_arg,
        default=20.0,
        help="chu kỳ heartbeat, 15–30 giây (mặc định 20)",
    )
    for code in CHANNELS:
        p.add_argument(
            f"--{code.lower()}",
            type=finite_arg,
            help=f"ép kênh {code} luôn bằng giá trị này",
        )
    p.add_argument(
        "--drop",
        type=positive_arg,
        help="giả mất mạng trong N giây (ngừng gửi cả telemetry lẫn heartbeat)",
    )
    p.add_argument(
        "--drop-after",
        type=finite_arg,
        default=30.0,
        help="bắt đầu mất mạng sau N giây chạy (mặc định 30)",
    )
    p.add_argument(
        "--count",
        type=int,
        default=0,
        help="tạo N mẫu rồi chờ broker xác nhận cả dữ liệu gửi bù; thiếu thì thoát mã 2 (mặc định 0 = chạy mãi)",
    )
    p.add_argument(
        "--seq-start",
        type=int,
        help="seq đầu tiên (mặc định chạy tiếp seq lần trước của MAC này)",
    )
    p.add_argument(
        "--no-ack", action="store_true", help="thực thi lệnh nhưng không gửi ACK"
    )
    p.add_argument(
        "--ack-delay", type=positive_arg, default=0, help="trễ ACK theo giây"
    )
    p.add_argument(
        "--batch-size", type=int, default=50, help="số mẫu tối đa mỗi lô gửi bù"
    )
    p.add_argument("--repeat-batch", action="store_true", help="gửi mỗi lô hai lần")
    p.add_argument(
        "--max-records", type=int, default=4096, help="số mẫu tối đa chờ gửi"
    )
    p.add_argument(
        "--max-commands", type=int, default=4096, help="số ID lệnh tối đa mỗi MAC"
    )
    args = p.parse_args(argv)
    if min(args.max_records, args.max_commands) < 1:
        p.error("max-records và max-commands phải dương")
    if args.batch_size < 1 or args.count < 0 or args.drop_after < 0:
        p.error("batch-size phải dương, count và drop-after không được âm")
    if not args.password:
        p.error("thiếu mật khẩu: dùng --password hoặc biến môi trường MQTT_PASSWORD")
    args.use_tls = args.tls or args.ca_cert is not None or args.port == 8883
    return args


def run(args):
    node = Node(
        STATE_DIR,
        args.mac,
        args.seq_start,
        max_records=args.max_records,
        max_commands=args.max_commands,
    )
    prefix = f"aquacare/nodes/{args.mac}/"
    sensors = Sensors(
        {
            k: getattr(args, k.lower())
            for k in CHANNELS
            if getattr(args, k.lower()) is not None
        }
    )
    events = Queue()
    connected = Event()
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"sim-{args.mac}",
        protocol=mqtt.MQTTv5,
    )
    client.username_pw_set(args.username or args.mac, args.password)
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    if args.use_tls:
        try:
            client.tls_set_context(build_ssl_context(args.ca_cert))
        except OSError as exc:
            log.error("Không thể nạp cấu hình TLS/CA: %s", exc)
            return 3

    def on_connect(c, userdata, flags, reason, properties):
        connected.set()
        if reason.is_failure:
            log.error("Broker từ chối kết nối: %s", reason)
            if reason.value in AUTH_FAILURES:
                events.put(("fatal", 1))
            return
        c.subscribe(prefix + "commands", qos=1)
        protocol = "MQTTS (TLS)" if args.use_tls else "MQTT"
        log.info("Đã kết nối %s %s:%s cho bo %s", protocol, args.host, args.port, args.mac)

    def on_connect_fail(c, userdata):
        # Paho gọi hàm này trong khối except khi tự thử lại rồi bỏ qua lỗi.
        # Chỉ dừng khi sai chứng chỉ; lỗi TLS khác có thể do broker đang khởi động.
        exc = sys.exc_info()[1]
        if isinstance(exc, ssl.SSLCertVerificationError):
            log.error("Bắt tay TLS với %s:%s thất bại: %s", args.host, args.port, exc)
            events.put(("fatal", 3))

    def on_publish(c, userdata, mid, reason, properties):
        if reason.is_failure:
            log.error("Broker từ chối mid=%s: %s", mid, reason)
        events.put(("published", (mid, reason.is_failure)))

    def connect():
        if args.use_tls:
            # Bắt tay trực tiếp để báo lỗi chứng chỉ trước khi Paho tự thử lại.
            try:
                client.connect(args.host, args.port, keepalive=60)
            except ssl.SSLError:
                raise
            except OSError as exc:
                log.warning("Chưa kết nối được broker, đang thử lại: %s", exc)
                client.connect_async(args.host, args.port, keepalive=60)
        else:
            client.connect_async(args.host, args.port, keepalive=60)
        client.loop_start()

    client.on_connect = on_connect
    client.on_connect_fail = on_connect_fail
    client.on_publish = on_publish
    client.on_message = lambda c, u, msg: events.put(("command", msg.payload))
    try:
        if not args.drop or args.drop_after > 0:
            connect()
            # Cho phép hoàn tất bắt tay trước mẫu đầu, vẫn đo khi broker vắng mặt.
            connected.wait(timeout=1)
        start = time.monotonic()
        next_sample = next_heartbeat = start
        drop_at = start + args.drop_after if args.drop else None
        resume = deadline = pending = None
        full_since = None
        delayed = deque()
        generated = 0
        repeat = False
        while True:
            now = time.monotonic()
            if drop_at is not None and now >= drop_at:
                log.warning("Giả mất mạng %ss", args.drop)
                client.disconnect()
                client.loop_stop()
                drop_at, resume = None, drop_at + args.drop
                # Không tính thời gian giả mất mạng vào các bộ đếm đã chạy.
                pause = max(0, resume - now)
                if deadline is not None:
                    deadline += pause
                if full_since is not None:
                    full_since += pause
            if resume is not None and now >= resume:
                resume = None
                connect()

            online = resume is None and client.is_connected()
            if now >= next_sample and (not args.count or generated < args.count):
                record = (
                    node.sample(sensors.read(), now_iso(), online=online)
                    if node.data["mask"]
                    else None
                )
                if record is not None:
                    full_since = None
                    log.info("Giả lập seq=%s %s", record["seq"], record["readings"])
                    generated += 1
                elif not node.data["mask"]:
                    full_since = None
                elif args.count and full_since is None:
                    full_since = max(now, resume or now)
                next_sample += args.interval
                if args.count and generated == args.count:
                    deadline = max(now, resume or now) + ACK_TIMEOUT

            if online:
                while delayed and delayed[0][0] <= now:
                    client.publish(prefix + "ack", encode(delayed.popleft()[1]), qos=1)
                if now >= next_heartbeat:
                    client.publish(
                        prefix + "heartbeat",
                        encode(heartbeat_payload(int(now - start))),
                    )
                    next_heartbeat = now + args.heartbeat
                # Paho tự gửi lại QoS 1 chưa được xác nhận khi kết nối lại.
                if pending is None and node.data["records"]:
                    first = node.data["records"][0]
                    if "telemetry" in first:
                        topic, payload = "telemetry", first["telemetry"]
                    else:
                        topic, payload = "offline-sync", node.batch(args.batch_size)
                    pending = client.publish(prefix + topic, encode(payload), qos=1).mid

            if full_since is not None and now - full_since >= ACK_TIMEOUT:
                log.error("Bộ đệm vẫn đầy, đã tạo %d/%d mẫu", generated, args.count)
                return 2
            if deadline is not None:
                if not node.data["records"] and not delayed:
                    return 0
                if now >= deadline:
                    log.error(
                        "Hết thời gian chờ, còn %d mẫu", len(node.data["records"])
                    )
                    return 2
            try:
                event, value = events.get(
                    timeout=min(0.05, max(0, next_sample - now))
                    if deadline is None
                    else 0.05
                )
            except Empty:
                continue
            if event == "fatal":
                return value
            if event == "command":
                ack = node.command(value)
                if ack and not args.no_ack:
                    delayed.append((time.monotonic() + args.ack_delay, ack))
            elif event == "published":
                mid, failed = value
                if mid != pending:
                    continue
                if failed:
                    return 2
                pending = None
                if node.data["batch"] and args.repeat_batch and not repeat:
                    repeat = True
                else:
                    node.confirm()
                    full_since = None
                    repeat = False
    except ssl.SSLError as exc:
        log.error("Bắt tay TLS với %s:%s thất bại: %s", args.host, args.port, exc)
        return 3
    except KeyboardInterrupt:
        return 2 if args.count else 0
    finally:
        client.disconnect()
        client.loop_stop()


def main(argv=None):
    sys.stderr.reconfigure(
        encoding="utf-8"
    )  # log tiếng Việt không bị lỗi khi chuyển hướng ra file trên Windows
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    sys.exit(run(parse_args(argv)))


if __name__ == "__main__":
    main()
