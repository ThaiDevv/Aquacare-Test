import datetime as dt
import json
import os
import pathlib
import queue
import secrets
import string
import subprocess
import sys
import threading
import time
import uuid


import paho.mqtt.client as mqtt
import requests

root = pathlib.Path(os.environ["OOP66_HOME"])
base = "http://127.0.0.1:18660/api/v1"
mac = "A1B2C3D4E5F6"
channels = ("PH", "TDS", "TEMP", "LEVEL")


def http(method, path, **kwargs):
    response = requests.request(method, base + path, timeout=15, **kwargs)
    response.raise_for_status()
    return response.json()


def database(query):
    result = subprocess.check_output(
        [
            "docker",
            "exec",
            "oop66-postgres",
            "psql",
            "-U",
            "postgres",
            "-At",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            query,
        ]
    )
    return result.decode().strip()


def generate_password():
    groups = (string.ascii_lowercase, string.ascii_uppercase, string.digits, "!@#$%")
    chars = [secrets.choice(group) for group in groups]
    alphabet = "".join(groups)
    chars.extend(secrets.choice(alphabet) for _ in range(20))
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


account_file = root / "customer.json"
if account_file.exists():
    account = json.loads(account_file.read_text())
else:
    account = {
        "email": "oop66-a@example.com",
        "password": generate_password(),
    }
    response = requests.post(
        base + "/auth/register",
        json={**account, "fullName": "OOP66 Customer A"},
        timeout=15,
    )
    response.raise_for_status()
    account_file.write_text(json.dumps(account))
token = http("POST", "/auth/login", json=account)["accessToken"]
auth = {"Authorization": "Bearer " + token}
pond = next(
    (p for p in http("GET", "/ponds", headers=auth) if p["pondName"] == "OOP66 A"), None
)
if not pond:
    pond = http(
        "POST",
        "/ponds",
        headers=auth,
        json={
            "pondName": "OOP66 A",
            "pondType": "ORNAMENTAL",
            "deviceMac": "A1:B2:C3:D4:E5:F6",
        },
    )
pond_id = pond["id"]
for attempt in range(30):
    if (
        database(
            f"select count(*) from iot_device_schema.device_runtime_states where logical_pond_id='{pond_id}'"
        )
        == "1"
    ):
        break
    time.sleep(1)
else:
    raise RuntimeError("Pond-to-device mapping did not propagate")
print("Pond A:", pond_id, flush=True)
root.joinpath("pond-id.txt").write_text(pond_id)

run = uuid.uuid4().hex[:8]
folder = pathlib.Path(os.environ["OOP66_OUT"]) / run
folder.mkdir(parents=True, exist_ok=True)


def save(name, payload):
    (folder / (name + ".json")).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
for minutes_ago in (16, 30, 44, 58):
    start = now - dt.timedelta(minutes=minutes_ago)
    end = start + dt.timedelta(seconds=5 * 149)
    used = database(
        f"select count(*) from iot_device_schema.telemetry_logs where logical_pond_id='{pond_id}' and recorded_at between '{start.isoformat()}' and '{end.isoformat()}'"
    )
    if used == "0":
        break
else:
    raise RuntimeError("No empty 12m25s interval in the previous hour")
seq_base = secrets.randbelow(1_000_000_000) + 2_000_000_000
records = []
for number in range(150):
    recorded = start + dt.timedelta(seconds=5 * number)
    records.append(
        {
            "seq": seq_base + number,
            "recordedAt": recorded.isoformat().replace("+00:00", "Z"),
            "readings": dict(
                zip(
                    channels,
                    (
                        round(7 + (number % 5) * 0.1, 1),
                        340 + number % 10,
                        27 + number % 3,
                        78 + number % 4,
                    ),
                )
            ),
        }
    )
batch_a = {"batchId": "lo-01-" + run, "overflowed": False, "records": records[:100]}
batch_b = {"batchId": "lo-02-" + run, "overflowed": False, "records": records[50:]}
command_topic = f"aquacare/nodes/{mac}/commands"
offline_topic = f"aquacare/nodes/{mac}/offline-sync"
subscribed = threading.Event()
acks = queue.Queue()
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="oop66-manual-" + run)
client.username_pw_set(mac, os.environ["MQTT_PASSWORD"])


def on_connect(c, u, flags, reason, props):
    if not reason.is_failure:
        c.subscribe(command_topic, qos=1)


def on_message(c, u, m):
    data = json.loads(m.payload)
    if data.get("cmd") == "OFFLINE_SYNC_ACK":
        acks.put(data)


client.on_connect = on_connect
client.on_subscribe = lambda *args: subscribed.set()
client.on_message = on_message
client.connect("127.0.0.1", 11666, 30)
client.loop_start()


def publish(label, batch, expected_rows, expected_accepted, expected_duplicate):
    save(label + "-sent", batch)
    info = client.publish(offline_topic, json.dumps(batch), qos=1)
    info.wait_for_publish(10)
    ack = acks.get(timeout=20)
    save(label + "-ack", ack)
    assert ack["batchId"] == batch["batchId"] and ack["status"] == "CONFIRMED", ack
    assert (
        ack["acceptedRecords"] == expected_accepted
        and ack["duplicateRecords"] == expected_duplicate
    ), ack
    actual = database(
        f"select count(*) from iot_device_schema.telemetry_logs where logical_pond_id='{pond_id}' and record_seq between {seq_base} and {seq_base+149} and is_offline_synced"
    )
    save(label + "-db-count", {"count": int(actual), "expected": expected_rows})
    print(label, "DB", actual, "ACK", ack, flush=True)
    assert int(actual) == expected_rows


try:
    assert subscribed.wait(8), "MQTT subscription not ready"
    publish("01-initial", batch_a, 400, 100, 0)
    for channel in channels:
        data = http(
            "GET",
            f"/ponds/{pond_id}/telemetry",
            headers=auth,
            params={
                "channel": channel,
                "from": records[0]["recordedAt"],
                "to": records[99]["recordedAt"],
            },
        )
        save("01-history-" + channel, data)
        assert len(data) == 100 and all(
            o["recordedAt"] == i["recordedAt"]
            and o["value"] == i["readings"][channel]
            and o["isOfflineSynced"]
            for o, i in zip(data, records[:100])
        ), channel
    publish("02-repeat", batch_a, 400, 0, 100)
    publish("03-overlap", batch_b, 600, 50, 50)
    detail = database(
        f"""select record_seq,channel_code,measured_value,recorded_at,is_offline_synced
        from iot_device_schema.telemetry_logs where logical_pond_id='{pond_id}'
        and record_seq between {seq_base} and {seq_base+149} order by 1,2"""
    )
    (folder / "db-600-verified.txt").write_text(detail + "\n", encoding="utf-8")
    observed = [
        (int(n), ch, float(value), dt.datetime.fromisoformat(t), flag)
        for n, ch, value, t, flag in (line.split("|") for line in detail.splitlines())
    ]
    assert observed == [
        (
            r["seq"],
            ch,
            r["readings"][ch],
            dt.datetime.fromisoformat(r["recordedAt"]),
            "t",
        )
        for r in records
        for ch in sorted(channels)
    ]

    # Replay only the initial range, after the 50 overlapping and 50 new records.
    def count_initial():
        return int(
            database(
                f"select count(*) from iot_device_schema.telemetry_logs where logical_pond_id='{pond_id}' and record_seq between {seq_base} and {seq_base+99}"
            )
        )

    before = count_initial()
    publish("04-replay", batch_a, 600, 0, 100)
    after = count_initial()
    save(
        "04-replay-confirmed",
        dict(
            topic=offline_topic,
            batchId=batch_a["batchId"],
            sequenceRange=[seq_base, seq_base + 99],
            postgresBefore=before,
            postgresAfter=after,
            ack=json.loads((folder / "04-replay-ack.json").read_text()),
        ),
    )
    assert before == after == 400
    print("Evidence:", folder, flush=True)
finally:
    client.disconnect()
    client.loop_stop()
