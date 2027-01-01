import os, pathlib, datetime as dt, secrets, json, queue, threading, subprocess, sys
import paho.mqtt.client as mqtt

out = pathlib.Path(os.environ["OOP66_OUT"])
out.mkdir(parents=True, exist_ok=True)
mac = "A1B2C3D4E5F6"
seq = 3700000000 + secrets.randbelow(90000000)
topic = f"aquacare/nodes/{mac}"


def now():
    return dt.datetime.now(dt.timezone.utc)


def snapshot():
    q = f"""select recorded_at,channel_code,measured_value,is_offline_synced
    from iot_device_schema.telemetry_logs where device_mac='{mac}' and record_seq={seq}
    order by recorded_at,channel_code"""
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
    ).splitlines()


ready = threading.Event()
acks = queue.Queue()
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"v43-{seq}")
client.username_pw_set(mac, os.environ["MQTT_PASSWORD"])
client.on_connect = lambda c, u, f, r, p: (
    c.subscribe(topic + "/commands", qos=1) if not r.is_failure else None
)
client.on_subscribe = lambda *args: ready.set()


def receive(c, u, m):
    ack = json.loads(m.payload)
    if ack.get("cmd") == "OFFLINE_SYNC_ACK":
        acks.put(ack)


client.on_message = receive
result = dict(
    case="TC-DEV-03.03", Started_At=now().isoformat(), mac=mac, seq=seq, steps=[]
)
assert not snapshot()
client.connect("127.0.0.1", 11666)
client.loop_start()
try:
    assert ready.wait(10)
    start = now().replace(microsecond=0) - dt.timedelta(minutes=50)
    for i, offset in enumerate([0, 5, 5]):
        stamp = (
            (start + dt.timedelta(seconds=offset)).isoformat().replace("+00:00", "Z")
        )
        batch = dict(
            batchId=f"v43-{seq}-{i}",
            overflowed=False,
            records=[
                dict(
                    seq=seq,
                    recordedAt=stamp,
                    readings=dict(PH=7.2, TDS=345, TEMP=27, LEVEL=80),
                )
            ],
        )
        client.publish(
            topic + "/offline-sync", json.dumps(batch), qos=1
        ).wait_for_publish(10)
        ack = acks.get(timeout=15)
        assert ack["batchId"] == batch["batchId"]
        rows = snapshot()
        expected = [1, 0] if i < 2 else [0, 1]
        stamps = [start + dt.timedelta(seconds=j) for j in ([0] if i == 0 else [0, 5])]
        keys = [
            (dt.datetime.fromisoformat(t), ch, flag)
            for t, ch, value, flag in (r.split("|") for r in rows)
        ]
        ok = (
            ack["status"] == "CONFIRMED"
            and [ack["acceptedRecords"], ack["duplicateRecords"]] == expected
            and keys
            == [(t, ch, "t") for t in stamps for ch in ["LEVEL", "PH", "TDS", "TEMP"]]
        )
        result["steps"].append(
            dict(
                sent=batch,
                ack=ack,
                expectedAcceptedDuplicate=expected,
                expectedRows=len(stamps) * 4,
                rows=rows,
                PASS=ok,
            )
        )
finally:
    client.disconnect()
    client.loop_stop()
result.update(
    Finished_At=now().isoformat(), PASS=all(s["PASS"] for s in result["steps"])
)
(out / f"v43-{seq}.json").write_text(
    json.dumps(result, indent=2) + "\n", encoding="utf-8"
)
for s in result["steps"]:
    print(s["ack"], len(s["rows"]), s["PASS"])
sys.exit(0 if result["PASS"] else 1)
