import uuid
import datetime as dt, json, os, pathlib, queue, secrets, subprocess, sys, threading, time

import paho.mqtt.client as mqtt
import requests, websocket

root = pathlib.Path(os.environ["OOP66_HOME"])
evidence = pathlib.Path(os.environ["OOP66_OUT"])
pid = str(uuid.UUID((root / "pond-id.txt").read_text().strip()))
mac = "A1B2C3D4E5F6"
prefix = "aquacare/nodes/" + mac
seq = 4_000_000_000 + secrets.randbelow(100_000_000)
tag = "oop66-concurrent-" + str(seq)
now = lambda: dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def save(name, o):
    (evidence / name).write_text(
        json.dumps(o, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def sql(q):
    return subprocess.check_output(
        [
            "docker",
            "exec",
            "oop66-postgres",
            "psql",
            "-U",
            "postgres",
            "-AtX",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            q,
        ],
        text=True,
    ).strip()


def connected(client_id, handler=None):
    mq = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    conn = threading.Event()
    mq.username_pw_set(mac, os.environ["MQTT_PASSWORD"])
    if handler:
        mq.on_connect = lambda c, u, f, r, p: c.subscribe(prefix + "/commands", qos=1)
        mq.on_subscribe = lambda *a: conn.set()
        mq.on_message = handler
    else:
        mq.on_connect = lambda *a: conn.set()
    mq.connect("127.0.0.1", 11666)
    mq.loop_start()
    assert conn.wait(5)
    return mq


def send(c, suffix, payload):
    mid = c.publish(prefix + "/" + suffix, json.dumps(payload), qos=1)
    mid.wait_for_publish(8)
    assert mid.is_published()


def make(s, t, ph=7.2):
    return dict(
        seq=s, recordedAt=iso(t), readings=dict(PH=ph, TDS=345, TEMP=27, LEVEL=80)
    )


ackq = queue.Queue()


def on_message(c, u, m):
    frame = json.loads(m.payload)
    if frame.get("cmd") == "OFFLINE_SYNC_ACK":
        ackq.put(frame)


backfill = connected(tag + "-batch", on_message)
live = connected(tag + "-live")
frames = []
errs = []
acks = []


def wait_ack(batch_id):
    end = time.monotonic() + 12
    while time.monotonic() < end:
        a = ackq.get(timeout=max(0.01, end - time.monotonic()))
        if a.get("batchId") == batch_id:
            return a
    raise RuntimeError("Missing ACK " + batch_id)


try:
    credentials = json.loads((root / "customer.json").read_text())
    r = requests.post(
        "http://127.0.0.1:18660/api/v1/auth/login", json=credentials, timeout=10
    )
    r.raise_for_status()
    w = websocket.create_connection(
        "ws://127.0.0.1:18660/ws/v1/ponds/" + pid + "/live",
        origin="http://localhost:5173",
        timeout=2,
    )
    w.send(json.dumps(dict(type="auth", token=r.json()["accessToken"])))
    running = threading.Event()
    running.set()

    def listen():
        while running.is_set():
            try:
                v = json.loads(w.recv())
                if v.get("type") == "telemetry":
                    frames.append({"receivedAt": iso(now()), **v})
            except websocket.WebSocketTimeoutException:
                continue
            except Exception as e:
                if running.is_set():
                    errs.append(str(e))
                return

    listener = threading.Thread(target=listen, daemon=True)
    listener.start()
    old = now() - dt.timedelta(minutes=35)

    def offline():
        try:
            for i in range(18):
                batch_id = f"{tag}-{i}"
                send(
                    backfill,
                    "offline-sync",
                    {
                        "batchId": batch_id,
                        "records": [
                            make(seq + j, old + dt.timedelta(seconds=5 * j))
                            for j in range(i * 20, (i + 1) * 20)
                        ],
                    },
                )
                a = wait_ack(batch_id)
                assert a["acceptedRecords"] == 20 and a["duplicateRecords"] == 0
                acks.append(a)
                time.sleep(1)
        except Exception as e:
            errs.append(str(e))

    sender = threading.Thread(target=offline)
    sender.start()
    time.sleep(0.5)
    live_seqs = []
    for i in range(4):
        current = seq + 360 + i
        live_seqs.append(current)
        send(live, "telemetry", make(current, now()))
        if i < 3:
            time.sleep(5)
    sender.join(40)
    time.sleep(2)
    running.clear()
    w.close()
    listener.join(5)
    by = {v["seq"]: v for v in frames if v["seq"] in live_seqs}
    delays = {
        s: round(
            (
                dt.datetime.fromisoformat(v["receivedAt"])
                - dt.datetime.fromisoformat(v["recordedAt"])
            ).total_seconds()
            * 1000,
            2,
        )
        for s, v in by.items()
    }
    offline_ws = [v for v in frames if seq <= v["seq"] < seq + 360]
    recorded = sql(
        f"select count(*) from iot_device_schema.telemetry_logs where device_mac='{mac}' and record_seq between {seq} and {seq+359} and is_offline_synced"
    )
    result = {
        "case": "TC-DEV-03.05",
        "Offline MQTT batches confirmed": len(acks),
        "Offline points in PostgreSQL": int(recorded),
        "Live samples sent": len(live_seqs),
        "Live samples received": len(by),
        "Live latency ms by seq": delays,
        "Offline frames on WebSocket": len(offline_ws),
        "Errors": errs,
        "PASS": not errs
        and len(acks) == 18
        and recorded == "1440"
        and len(by) == 4
        and len([v for v in frames if v["seq"] in live_seqs]) == 4
        and not offline_ws
        and all(0 <= d < 1000 for d in delays.values()),
    }
    save("09-realtime-frames.json", frames)
    save("09-concurrent-acks.json", acks)
    save("09-result.json", result)
    print(json.dumps(result, indent=2), flush=True)

    sys.exit(0 if result["PASS"] else 1)
finally:
    for c in (backfill, live):
        c.disconnect()
        c.loop_stop()
