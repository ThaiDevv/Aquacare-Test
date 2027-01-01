"""Run alongside outage.py (1x) to preserve the simulator buffer before ACKs."""

import datetime as dt
import json
import os
from pathlib import Path
import time
import uuid
import requests

root = Path(os.environ["OOP66_HOME"])
out = Path(os.environ["OOP66_OUT"])
base = "http://127.0.0.1:18660/api/v1"
deadline = time.monotonic() + 1960


def wait_for(predicate):
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(0.25)
    raise TimeoutError("No complete buffer or simulator result in OOP66_OUT")


def snapshot():
    for path in out.glob("state-*/A1B2C3D4E5F6.json"):
        records = json.loads(path.read_text(encoding="utf-8"))["records"]
        if len(records) == 360:
            return path.parent.name.removeprefix("state-"), records


def save(suffix, data):
    (out / f"08-{nonce}-{suffix}.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )


def timestamp(value):
    return dt.datetime.fromisoformat(value)


nonce, records = wait_for(snapshot)
save("buffer", records)
result = out / f"08-{nonce}-result.json"
wait_for(result.exists)
time.sleep(0.5)
check = json.loads(result.read_text(encoding="utf-8"))
assert check["PASS"] and check["Clock multiplier"] == 1
assert all(
    b["seq"] == a["seq"] + 1 and timestamp(b["recordedAt"]) > timestamp(a["recordedAt"])
    for a, b in zip(records, records[1:])
)
pid = uuid.UUID((root / "pond-id.txt").read_text().strip())
login = requests.post(
    base + "/auth/login",
    json=json.loads((root / "customer.json").read_text()),
    timeout=15,
)
login.raise_for_status()
summary = {}
for channel in ["PH", "TDS", "TEMP", "LEVEL"]:
    params = {
        "channel": channel,
        "from": records[0]["recordedAt"],
        "to": records[-1]["recordedAt"],
    }
    response = requests.get(
        f"{base}/ponds/{pid}/telemetry",
        headers={"Authorization": "Bearer " + login.json()["accessToken"]},
        params=params,
        timeout=20,
    )
    response.raise_for_status()
    points = response.json()
    save("history-" + channel, points)
    ok = len(points) == 360 and all(
        timestamp(p["recordedAt"]) == timestamp(r["recordedAt"])
        and p["value"] == r["readings"][channel]
        and p["isOfflineSynced"] is True
        for p, r in zip(points, records)
    )
    summary[channel] = dict(count=len(points), http=response.status_code, PASS=ok)
save(
    "history-check",
    dict(channels=summary, Finished_At=dt.datetime.now(dt.timezone.utc).isoformat()),
)
print(summary)
assert all(row["PASS"] for row in summary.values())
