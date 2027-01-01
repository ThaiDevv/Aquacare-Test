import datetime as dt, json, os, pathlib, queue, secrets, subprocess, sys, threading, time, uuid

import paho.mqtt.client as mqtt
import requests

root = pathlib.Path(os.environ["OOP66_HOME"])
out = pathlib.Path(os.environ["OOP66_OUT"])
pid = str(uuid.UUID((root / "pond-id.txt").read_text().strip()))
seq = 4_200_000_000 + secrets.randbelow(80_000_000)
mac = "A1B2C3D4E5F6"
topic = f"aquacare/nodes/{mac}"
batch_id = f"oop66-old-threshold-{seq}"
base = "http://127.0.0.1:18660/api/v1"
login = requests.post(
    base + "/auth/login",
    json=json.loads((root / "customer.json").read_text()),
    timeout=10,
)
login.raise_for_status()
headers = {"Authorization": "Bearer " + login.json()["accessToken"]}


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


def projection():
    return sql(
        f"select min_threshold,max_threshold,hold_seconds,breach_state from iot_device_schema.threshold_projection where logical_pond_id='{pid}' and channel_code='PH'"
    ).split("|")


def patch(hold):
    r = requests.patch(
        base + f"/ponds/{pid}/sensors/PH",
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
        json={
            "threshold": {"min": float(low), "max": float(high), "holdSeconds": hold}
        },
        timeout=10,
    )
    r.raise_for_status()
    for _ in range(30):
        if int(projection()[2]) == hold:
            return
        time.sleep(0.25)
    raise RuntimeError("Threshold change not synchronized")


def alert_count():
    return int(
        sql(
            f"select count(*) from iot_device_schema.outbox_events where event_type='ThresholdBreached' and payload ->> 'pondId'='{pid}' and payload ->> 'channel'='PH'"
        )
    )


def make(i, t, value):
    return dict(
        seq=seq + i,
        recordedAt=t.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        readings={"PH": value},
    )


def now():
    return dt.datetime.now(dt.timezone.utc)


low, high, hold, state = projection()
assert state == "NORMAL" and float(high) < 9
ready = threading.Event()
acks = queue.Queue()
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=batch_id)
c.username_pw_set(mac, os.environ["MQTT_PASSWORD"])
c.on_connect = lambda c, u, f, r, p: c.subscribe(topic + "/commands", qos=1)
c.on_subscribe = lambda *args: ready.set()


def receive(c, u, msg):
    frame = json.loads(msg.payload)
    if frame.get("cmd") == "OFFLINE_SYNC_ACK" and frame.get("batchId") == batch_id:
        acks.put(frame)


c.on_message = receive


def send(k, p):
    m = c.publish(topic + "/" + k, json.dumps(p), qos=1)
    m.wait_for_publish(8)
    assert m.is_published()


c.connect("127.0.0.1", 11666)
c.loop_start()
try:
    assert ready.wait(8)
    patch(0)
    baseline = alert_count()
    old = now() - dt.timedelta(minutes=45)
    packet = {
        "batchId": batch_id,
        "records": [make(i, old + dt.timedelta(seconds=65 * i), 9) for i in range(3)],
    }
    send("offline-sync", packet)
    ack = acks.get(timeout=12)
    time.sleep(2)
    after = alert_count()
    stored = int(
        sql(
            f"select count(*) from iot_device_schema.telemetry_logs where device_mac='{mac}' and record_seq between {seq} and {seq+2} and channel_code='PH' and measured_value=9 and is_offline_synced"
        )
    )
    state_after_offline = projection()[3]
    send("telemetry", make(3, now(), 9))
    time.sleep(2)
    positive = alert_count()
    positive_state = projection()[3]
finally:
    try:
        send("telemetry", make(4, now(), 7.2))
        time.sleep(1)
        patch(int(hold))
    finally:
        c.disconnect()
        c.loop_stop()
restored = projection()
data = {
    "case": "TC-OOP42-04",
    "batchId": batch_id,
    "PH upper threshold": float(high),
    "Hold during verification sec": 0,
    "Old PH samples stored at 9.0": stored,
    "Offline ACK": ack,
    "Breach events before": baseline,
    "Breach events after offline": after,
    "PH state after offline": state_after_offline,
    "Breach events after live positive control": positive,
    "Positive control PH state": positive_state,
    "Restored hold / PH state": restored[2:],
    "PASS": stored == 3
    and ack["acceptedRecords"] == 3
    and baseline == after
    and state_after_offline == "NORMAL"
    and positive == baseline + 1
    and positive_state == "BREACHED"
    and restored[2:] == [hold, "NORMAL"],
}
(out / "10-result-verified.json").write_text(
    json.dumps(data, indent=2), encoding="utf-8"
)
print(json.dumps(data, indent=2))

sys.exit(0 if data["PASS"] else 1)
