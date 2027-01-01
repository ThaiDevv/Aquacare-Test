import datetime as dt, json, os, pathlib, re, secrets, subprocess, sys, time, uuid

out = pathlib.Path(os.environ["OOP66_OUT"])
out.mkdir(parents=True, exist_ok=True)
factor = int(os.getenv("CLOCK_FACTOR", "1"))
assert factor in (1, 30)
nonce = uuid.uuid4().hex[:8]
seq = 3_600_000_000 + secrets.randbelow(100_000_000)
harness = r"""
import datetime as dt,os,pathlib,sys,time,types
if os.getenv('OOP66_LIB'): sys.path.insert(0,os.environ['OOP66_LIB'])
sys.path.insert(0,str(pathlib.Path(os.environ['OOP66_ROOT'])/'tools/node-simulator'))
import simulator
simulator.STATE_DIR=pathlib.Path(os.environ['OOP66_OUT'])/('state-'+sys.argv.pop(1))
if os.getenv('CLOCK_FACTOR')=='30':
    real_start=time.monotonic()
    virtual_start=dt.datetime.now(dt.timezone.utc)-dt.timedelta(minutes=31)
    factor=30
    def elapsed():return (time.monotonic()-real_start)*factor
    simulator.time=types.SimpleNamespace(monotonic=lambda:real_start+elapsed())
    simulator.now_iso=lambda:(virtual_start+dt.timedelta(seconds=elapsed())).isoformat(timespec='milliseconds').replace('+00:00','Z')
    simulator.ACK_TIMEOUT*=factor
simulator.main()
"""
env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
started = dt.datetime.now(dt.timezone.utc).isoformat()
t = time.monotonic()
log = out / f"08-{nonce}-simulator.txt"
with log.open("w", encoding="utf-8") as f:
    result = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-c",
            harness,
            nonce,
            "--mac",
            "A1B2C3D4E5F6",
            "--host",
            "127.0.0.1",
            "--port",
            "11666",
            "--drop",
            "1800",
            "--drop-after",
            "0",
            "--interval",
            "5",
            "--count",
            "360",
            "--seq-start",
            str(seq),
            "--batch-size",
            "50",
        ],
        env=env,
        stdout=f,
        stderr=subprocess.STDOUT,
        timeout=1800 // factor + 120,
    )


def db(query):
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
            query,
        ],
        text=True,
    ).strip()


logged = [int(x) for x in re.findall(r"seq=(\d+)", log.read_text(encoding="utf-8"))]
q = f"select count(*),count(distinct record_seq),count(*) filter (where is_offline_synced),min(record_seq),max(record_seq) from iot_device_schema.telemetry_logs where device_mac='A1B2C3D4E5F6' and record_seq between {seq} and {seq+359}"
expected = f"1440|360|1440|{seq}|{seq+359}"
for _ in range(20):
    observed = db(q)
    if observed == expected:
        break
    time.sleep(0.5)
detail = db(
    f"select record_seq,count(*),count(distinct channel_code) from iot_device_schema.telemetry_logs where device_mac='A1B2C3D4E5F6' and record_seq between {seq} and {seq+359} group by 1 order by 1"
)
data = {
    "Case": "TC-OOP42-01",
    "Simulated outage seconds": 1800,
    "Started_At": started,
    "Finished_At": dt.datetime.now(dt.timezone.utc).isoformat(),
    "Clock multiplier": factor,
    "Wall seconds including verification": round(time.monotonic() - t, 2),
    "Simulator exit": result.returncode,
    "Generated records": len(logged),
    "PostgreSQL rows": observed,
    "Expected rows / sequences / offline rows / first and last seq": expected,
    "PASS": time.monotonic() - t >= 1800 / factor
    and result.returncode == 0
    and logged == list(range(seq, seq + 360))
    and observed == expected
    and detail.splitlines() == [f"{n}|4|4" for n in range(seq, seq + 360)],
}
(out / f"08-{nonce}-db-count-by-seq.txt").write_text(detail + "\n", encoding="utf-8")
(out / f"08-{nonce}-result.json").write_text(
    json.dumps(data, indent=2), encoding="utf-8"
)
print(json.dumps(data, indent=2))

sys.exit(0 if data["PASS"] else 1)
