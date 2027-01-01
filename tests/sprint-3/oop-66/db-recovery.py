import datetime as dt, json, os, pathlib, queue, secrets, subprocess, sys, threading, time, uuid

import paho.mqtt.client as mqtt


def docker(*args):
    return subprocess.check_output(
        ["docker", *args], stderr=subprocess.STDOUT, encoding="utf-8", errors="replace"
    ).strip()


db = "oop66-postgres"
mac = "A1B2C3D4E5F6"
topic = f"aquacare/nodes/{mac}"
run_id = uuid.uuid4().hex[:8]
folder = pathlib.Path(os.environ["OOP66_OUT"])
batch_id = "oop66-db-recovery-" + run_id
seq = 3_000_000_000 + secrets.randbelow(500_000_000)
start = dt.datetime.now(dt.timezone.utc).replace(microsecond=0) - dt.timedelta(
    minutes=3
)
batch = {
    "batchId": batch_id,
    "records": [
        {
            "seq": seq + i,
            "recordedAt": (start + dt.timedelta(seconds=i * 5))
            .isoformat()
            .replace("+00:00", "Z"),
            "readings": {"PH": 7.1 + i * 0.1, "TDS": 345 + i, "TEMP": 28, "LEVEL": 80},
        }
        for i in range(3)
    ],
}
wire = json.dumps(batch)
log_start = dt.datetime.now(dt.timezone.utc).isoformat()


def save(label, data):
    (folder / f"07-{run_id}-{label}.json").write_text(
        json.dumps(data, indent=2), encoding="utf-8"
    )


def dbrows():
    return docker(
        "exec",
        db,
        "psql",
        "-U",
        "postgres",
        "-AtX",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        f"select count(*) from iot_device_schema.offline_sync_batches where batch_id='{batch_id}'; select count(*) from iot_device_schema.telemetry_logs where device_mac='{mac}' and record_seq between {seq} and {seq+2} and is_offline_synced",
    ).splitlines()


if (
    sys.argv[1:] != ["--stop-oop66-postgres"]
    or docker(
        "inspect",
        "--format",
        '{{ index .Config.Labels "com.docker.compose.project" }}',
        db,
    )
    != "oop66"
):
    sys.exit("Requires --stop-oop66-postgres and isolated Compose project oop66")
assert docker("inspect", "--format", "{{.State.Health.Status}}", db) == "healthy"
assert dbrows() == ["0", "0"]
sub = threading.Event()
acks = queue.Queue()
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2, client_id="oop66-recover-" + run_id
)
client.username_pw_set(mac, os.environ["MQTT_PASSWORD"])
client.on_connect = lambda c, u, f, r, p: (
    c.subscribe(topic + "/commands", qos=1) if not r.is_failure else None
)
client.on_subscribe = lambda *a: sub.set()


def receive(c, u, m):
    frame = json.loads(m.payload)
    if frame.get("batchId") == batch_id and frame.get("cmd") == "OFFLINE_SYNC_ACK":
        acks.put(frame)


client.on_message = receive
client.connect("127.0.0.1", 11666)
client.loop_start()


def send():
    packet = client.publish(topic + "/offline-sync", wire, qos=1)
    packet.wait_for_publish(8)
    assert packet.is_published(), "No MQTT broker PUBACK"


def health():
    return docker(
        "inspect", "--format", "{{.State.Status}} {{.State.Health.Status}}", db
    )


try:
    assert sub.wait(8)
    save("payload", batch)
    try:
        docker("stop", db)
        assert health().startswith("exited")
        print("PostgreSQL stopped; publishing", batch_id, flush=True)
        send()
        try:
            offline_ack = acks.get(timeout=15)
        except queue.Empty:
            offline_ack = None
        save(
            "db-stopped",
            {
                "dockerState": health(),
                "brokerPubAck": True,
                "applicationAck": offline_ack,
                "observationSeconds": 15,
            },
        )
        assert offline_ack is None, offline_ack
    finally:
        docker("start", db)
        for _ in range(45):
            if health() == "running healthy":
                break
            time.sleep(1)
        else:
            raise RuntimeError("PostgreSQL did not become healthy")
    before = dbrows()
    assert before in (["0", "0"], ["1", "12"]), before
    try:
        recovered = acks.get(timeout=8)
        recovery = "MQTT redelivery without a second client publish"
    except queue.Empty:
        send()
        recovered = acks.get(timeout=20)
        recovery = "Client replay after PostgreSQL recovery"
    counts = dbrows()
    print("PostgreSQL healthy;", recovery, flush=True)
    assert (
        recovered["status"],
        recovered["acceptedRecords"],
        recovered["duplicateRecords"],
    ) == ("CONFIRMED", 3, 0), recovered
    assert counts == ["1", "12"], counts
    send()
    repeat = acks.get(timeout=20)
    repeats = dbrows()
    assert (
        repeat["status"],
        repeat["acceptedRecords"],
        repeat["duplicateRecords"],
    ) == ("CONFIRMED", 0, 3), repeat
    assert repeats == counts
    save(
        "recovered",
        {
            "beforeRetry": before,
            "recoveryMode": recovery,
            "recoveryAck": recovered,
            "afterRetry": counts,
            "repeatAck": repeat,
            "afterRepeat": repeats,
            "countOrder": ["batches", "telemetryRows"],
        },
    )
    print(
        json.dumps(
            {
                "noAckDuringOutage": True,
                "beforeRetry": before,
                "afterRetry": counts,
                "afterRepeat": repeats,
                "batchId": batch_id,
                "dockerState": health(),
            }
        )
    )
finally:
    client.disconnect()
    client.loop_stop()
    lines = docker("logs", "--since", log_start, "oop66-svc-iot-device").splitlines()
    (folder / f"07-{run_id}-backend.txt").write_text(
        "\n".join(s for s in lines if batch_id in s) + "\n", encoding="utf-8"
    )
