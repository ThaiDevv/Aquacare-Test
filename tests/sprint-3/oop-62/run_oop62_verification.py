#!/usr/bin/env python3
"""Independent verification suite for OOP-62 (OOP-37: svc-pond-config Hide/Disable & Layout).

Runs against an isolated Docker Compose stack built from ngnsusinn/aquacare-oosd PR #53
without mutating the source checkout. Never writes real credentials or raw JWTs to logs.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

TZ_VN = timezone(timedelta(hours=7))

CSV_HEADERS = [
    "Execution_ID", "Test_Run_ID", "Sprint", "Build_Commit", "Environment",
    "Platform", "Requirement_IDs", "Test_Case_ID", "Test_Case_Version",
    "Test_Case_Title", "Test_Level", "Test_Type", "Execution_Mode",
    "Priority", "Preconditions", "Test_Data", "Test_Steps",
    "Expected_Result", "Actual_Result", "Status", "Evidence_URLs",
    "Tester", "Started_At", "Finished_At", "Duration_Seconds",
    "Review_Status", "Notes",
]


def now_iso() -> str:
    return datetime.now(TZ_VN).isoformat(timespec="milliseconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def redact(text: str, secrets_list: list[str]) -> str:
    out = text
    for s in secrets_list:
        if s and len(s) >= 8:
            out = out.replace(s, "[REDACTED]")
    out = re.sub(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", "[REDACTED_JWT]", out)
    return out


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip()
    return env


def run_cmd(args: list[str], cwd: Path | None = None, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def http_req(
    base_url: str,
    method: str,
    path: str,
    token: str | None = None,
    body: Any = None,
    headers: dict[str, str] | None = None,
    raw_body: str | None = None,
    timeout: int = 15,
) -> tuple[int, dict[str, str], str]:
    url = base_url.rstrip("/") + path
    hdrs: dict[str, str] = {"Accept": "application/json"}
    if token is not None:
        hdrs["Authorization"] = f"Bearer {token}"
    data: bytes | None = None
    if raw_body is not None:
        data = raw_body.encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_hdrs, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        resp_hdrs = {k.lower(): v for k, v in e.headers.items()}
        return e.code, resp_hdrs, e.read().decode("utf-8", errors="replace")


def psql(pg_container: str, user: str, password: str, sql: str, db: str = "postgres") -> tuple[int, str, str]:
    res = run_cmd([
        "docker", "exec", "-e", f"PGPASSWORD={password}", pg_container,
        "psql", "-U", user, "-d", db, "-v", "ON_ERROR_STOP=1", "-t", "-A", "-c", sql,
    ])
    return res.returncode, res.stdout.strip(), res.stderr.strip()


def psql_table(pg_container: str, user: str, password: str, sql: str, db: str = "postgres") -> tuple[int, str, str]:
    res = run_cmd([
        "docker", "exec", "-e", f"PGPASSWORD={password}", pg_container,
        "psql", "-U", user, "-d", db, "-c", sql,
    ])
    return res.returncode, res.stdout.strip(), res.stderr.strip()


def wait_for(predicate, timeout: float = 15.0, interval: float = 0.5) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


def append_step(steps_path: Path, event: dict[str, Any]) -> None:
    with steps_path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


class Verifier:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.src = Path(args.source).resolve()
        self.stack_dir = Path(args.stack_dir).resolve()
        self.env = load_env(self.stack_dir / ".env")
        self.secrets = [
            v for k, v in self.env.items()
            if "PASS" in k or "SECRET" in k
        ]
        self.out_dir = Path(args.evidence).resolve()
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.steps_path = self.out_dir / "steps.jsonl"
        self.plan_path = Path(args.plan).resolve()
        self.plan: list[dict[str, Any]] = json.loads(self.plan_path.read_text(encoding="utf-8"))
        self.plan_by_id = {c["id"]: c for c in self.plan}
        self.base_url = args.base_url.rstrip("/")
        self.pg = args.pg_container
        self.pg_admin = self.env.get("POSTGRES_USER", "postgres")
        self.pg_admin_pw = self.env["POSTGRES_PASSWORD"]
        self.rmq_user = self.env.get("RABBITMQ_DEFAULT_USER", "aquacare")
        self.rmq_pw = self.env["RABBITMQ_DEFAULT_PASS"]
        self.rmq_url = args.rmq_url.rstrip("/")
        self.compose_file = str(self.stack_dir / "docker-compose.oop62.yml")
        self.env_file = str(self.stack_dir / ".env")
        self.token_a = ""
        self.token_b = ""
        self.token_admin = ""
        self.user_a_id = ""
        self.pond_a = ""
        self.pond_b = ""
        self.pond_no_mac = ""
        self.key_k1 = str(uuid.uuid4())
        self.key_a = str(uuid.uuid4())
        self.key_b = str(uuid.uuid4())
        self.results: list[dict[str, Any]] = []
        self.state_path = self.stack_dir / "qa-runtime-state.json"

    def write_log(self, case_id: str, filename: str, lines: list[str]) -> dict[str, str]:
        case_dir = self.out_dir / case_id
        case_dir.mkdir(parents=True, exist_ok=True)
        p = case_dir / filename
        p.write_text(redact("\n".join(lines) + "\n", self.secrets), encoding="utf-8", newline="\n")
        return {"path": f"{case_id}/{filename}", "sha256": sha256_file(p)}

    def outbox_counts(self, pond_id: str) -> dict[str, int]:
        sql = f"""
            SELECT event_type || ':' || COALESCE(payload->>'actionCode', payload->>'samplingEnabled', ''), COUNT(*)
            FROM pond_config_schema.outbox_events
            WHERE aggregate_id = '{pond_id}'
            GROUP BY 1 ORDER BY 1;
        """
        rc, out, err = psql(self.pg, self.pg_admin, self.pg_admin_pw, sql)
        assert rc == 0, f"outbox query failed: {err}"
        counts: dict[str, int] = {}
        for line in out.splitlines():
            if "|" in line:
                k, v = line.split("|", 1)
                counts[k.strip()] = int(v.strip())
        return counts

    def audit_counts(self, pond_id: str) -> dict[str, int]:
        sql = f"""
            SELECT action_code, COUNT(*)
            FROM identity_schema.audit_logs
            WHERE detail->>'pondId' = '{pond_id}'
            GROUP BY 1 ORDER BY 1;
        """
        rc, out, err = psql(self.pg, self.pg_admin, self.pg_admin_pw, sql)
        assert rc == 0, f"audit query failed: {err}"
        counts: dict[str, int] = {}
        for line in out.splitlines():
            if "|" in line:
                k, v = line.split("|", 1)
                counts[k.strip()] = int(v.strip())
        return counts

    def telemetry_ph_count(self, pond_id: str) -> int:
        sql = f"SELECT COUNT(*) FROM iot_device_schema.telemetry_logs WHERE logical_pond_id = '{pond_id}' AND channel_code = 'PH';"
        rc, out, err = psql(self.pg, self.pg_admin, self.pg_admin_pw, sql)
        assert rc == 0, f"telemetry query failed: {err}"
        return int(out.strip() or "0")

    def rmq_setup_spy_queue(self) -> None:
        auth = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        auth.add_password(None, self.rmq_url, self.rmq_user, self.rmq_pw)
        opener = urllib.request.build_opener(urllib.request.HTTPBasicAuthHandler(auth))
        def call(method: str, path: str, body: Any = None) -> tuple[int, str]:
            data = json.dumps(body).encode("utf-8") if body is not None else None
            req = urllib.request.Request(
                self.rmq_url + path,
                data=data,
                headers={"Content-Type": "application/json"},
                method=method,
            )
            try:
                with opener.open(req, timeout=10) as r:
                    return r.status, r.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode("utf-8", errors="replace")
        # Create durable spy queue bound to aquacare.events for pond.sensor-mask.changed and audit.sensitive-action.performed
        call("PUT", "/api/queues/%2F/qa.oop62.events", {"durable": True, "auto_delete": False})
        call("POST", "/api/bindings/%2F/e/aquacare.events/q/qa.oop62.events", {"routing_key": "pond.sensor-mask.changed"})
        call("POST", "/api/bindings/%2F/e/aquacare.events/q/qa.oop62.events", {"routing_key": "audit.sensitive-action.performed"})

    def register_and_login(self, email: str, password: str, full_name: str) -> tuple[str, str]:
        st, _, body = http_req(
            self.base_url, "POST", "/auth/register",
            body={"email": email, "password": password, "fullName": full_name},
        )
        if st not in (200, 201, 409):
            raise RuntimeError(f"register {email} failed: {st} {body}")
        st, _, body = http_req(
            self.base_url, "POST", "/auth/login",
            body={"email": email, "password": password},
        )
        if st != 200:
            raise RuntimeError(f"login {email} failed: {st} {body}")
        data = json.loads(body)
        token = data["accessToken"]
        self.secrets.append(token)
        if data.get("refreshToken"):
            self.secrets.append(data["refreshToken"])
        st2, _, me = http_req(self.base_url, "GET", "/auth/me", token=token)
        if st2 != 200:
            raise RuntimeError(f"auth/me {email} failed: {st2} {me}")
        return token, json.loads(me)["id"]

    def ensure_fixtures(self) -> None:
        self.rmq_setup_spy_queue()
        pw_a = self.env["CUSTOMER_A_PASS"]
        pw_b = self.env["CUSTOMER_B_PASS"]
        pw_admin = self.env["SEED_USER_PASSWORD"]
        self.token_a, self.user_a_id = self.register_and_login("qa-oop62-a@aquacare.test", pw_a, "QA Customer A")
        self.token_b, _ = self.register_and_login("qa-oop62-b@aquacare.test", pw_b, "QA Customer B")
        st, _, body = http_req(
            self.base_url, "POST", "/auth/login",
            body={"email": "admin@aquacare.local", "password": pw_admin},
        )
        if st != 200:
            raise RuntimeError(f"admin login failed: {st} {body}")
        adm_data = json.loads(body)
        self.token_admin = adm_data["accessToken"]
        self.secrets.append(self.token_admin)
        if adm_data.get("refreshToken"):
            self.secrets.append(adm_data["refreshToken"])

        # Create pondA (MAC A1:B2:C3:D4:E5:F6), pondB (B1:B2:C3:D4:E5:F6), pondNoMac (create then unbind)
        def ensure_pond(name: str, ptype: str, mac: str) -> str:
            st, _, body = http_req(self.base_url, "GET", "/ponds", token=self.token_a)
            for p in json.loads(body):
                if p["pondName"] == name:
                    return p["id"]
            st, _, body = http_req(
                self.base_url, "POST", "/ponds", token=self.token_a,
                body={"pondName": name, "pondType": ptype, "deviceMac": mac},
            )
            if st != 201:
                raise RuntimeError(f"create pond {name} failed: {st} {body}")
            return json.loads(body)["id"]

        self.pond_a = ensure_pond("OOP-62 Ao A (Bound)", "COMMERCIAL", "A1:B2:C3:D4:E5:F6")
        self.pond_b = ensure_pond("OOP-62 Ao B (Layout)", "RAS", "B1:B2:C3:D4:E5:F6")
        self.pond_no_mac = ensure_pond("OOP-62 Ao C (Unbound)", "NURSERY", "C1:B2:C3:D4:E5:F6")
        # Ensure pondNoMac is unbound
        st, _, body = http_req(self.base_url, "GET", f"/ponds/{self.pond_no_mac}", token=self.token_a)
        if json.loads(body).get("deviceMac"):
            st, _, _ = http_req(self.base_url, "DELETE", f"/ponds/{self.pond_no_mac}/mac", token=self.token_a)
            assert st == 204
        # Wait briefly for svc-iot-device to consume MacBound event for pondA
        wait_for(
            lambda: psql(
                self.pg, self.pg_admin, self.pg_admin_pw,
                f"SELECT COUNT(*) FROM iot_device_schema.device_runtime_states WHERE logical_pond_id = '{self.pond_a}';",
            )[1].strip() == "1",
            timeout=15,
        )
        # Save non-secret IDs only (and note: NO tokens stored here!)
        self.state_path.write_text(json.dumps({
            "pondA": self.pond_a,
            "pondB": self.pond_b,
            "pondNoMac": self.pond_no_mac,
            "keyK1": self.key_k1,
            "keyA": self.key_a,
            "keyB": self.key_b,
            "userAEmail": "qa-oop62-a@aquacare.test",
            "userBEmail": "qa-oop62-b@aquacare.test",
            "adminEmail": "admin@aquacare.local",
        }, indent=2), encoding="utf-8")

    def run_case(self, case_id: str, fn) -> None:
        meta = self.plan_by_id[case_id]
        started = now_iso()
        t0 = time.monotonic()
        append_step(self.steps_path, {"at": started, "event": "begin", "case": case_id})
        evidence: list[dict[str, str]] = []
        status = "PASSED"
        actual = ""
        notes = ""
        try:
            status, actual, notes, evidence = fn()
        except AssertionError as exc:
            status = "FAILED"
            actual = f"Kiểm chứng thất bại: {exc}"
            ev = self.write_log(case_id, "00-failure.log", [f"ASSERTION FAILED at {now_iso()}", str(exc)])
            evidence.append(ev)
        except Exception as exc:
            status = "FAILED"
            actual = f"Lỗi thực thi: {type(exc).__name__}: {exc}"
            ev = self.write_log(case_id, "00-error.log", [f"ERROR at {now_iso()}", repr(exc)])
            evidence.append(ev)
        finished = now_iso()
        dur = round(time.monotonic() - t0, 2)
        append_step(self.steps_path, {
            "at": finished, "event": "end", "case": case_id,
            "status": status, "actual": actual, "notes": notes, "mode": "AUTOMATED",
        })
        self.results.append({
            "case": meta, "status": status, "actual": actual, "notes": notes,
            "started": started, "finished": finished, "duration": dur,
            "evidence": evidence, "mode": "AUTOMATED",
        })
        print(f"[{status}] {case_id} ({dur}s) - {actual[:120]}")

    def restart_pond_config(self) -> None:
        res = run_cmd([
            "docker", "compose", "-p", "aquacare-oop62",
            "-f", self.compose_file, "--env-file", self.env_file,
            "restart", "svc-pond-config",
        ], timeout=120)
        assert res.returncode == 0, f"restart failed: {res.stderr}"
        ok = wait_for(
            lambda: run_cmd([
                "docker", "exec", "oop62-svc-pond-config",
                "curl", "-fsS", "--max-time", "3", "http://127.0.0.1:8082/health/ready",
            ]).returncode == 0,
            timeout=60, interval=1.0,
        )
        assert ok, "svc-pond-config did not become healthy after restart"

    # ---- Individual Test Cases ----

    def tc_oop37_01(self):
        lines = [f"=== TC-OOP37-01 Build, Checkstyle, Flyway V1-V4 & Health ({now_iso()}) ==="]
        cs_log = self.stack_dir / "maven-checkstyle.log"
        if cs_log.exists():
            raw = cs_log.read_bytes()
            if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
                cs_txt = raw.decode("utf-16", errors="replace")
            else:
                cs_txt = raw.decode("utf-8", errors="replace")
        else:
            cs_txt = ""
        assert "0 Checkstyle violations" in cs_txt and "BUILD SUCCESS" in cs_txt, "Maven Checkstyle log missing success"
        lines.append("Maven Checkstyle: BUILD SUCCESS, 0 Checkstyle violations (svc-common, svc-pond-config).")

        res = run_cmd(["docker", "compose", "-p", "aquacare-oop62", "-f", self.compose_file, "ps", "--format", "{{.Name}} | {{.Status}}"])
        assert res.returncode == 0, f"docker compose ps failed: {res.stderr}"
        lines.append("--- Containers ---")
        lines.append(res.stdout.strip())
        for svc in ["oop62-postgres", "oop62-event-bus", "oop62-mqtt-broker", "oop62-svc-identity", "oop62-svc-pond-config", "oop62-svc-iot-device", "oop62-api-gateway"]:
            assert svc in res.stdout and "healthy" in res.stdout, f"Container {svc} not healthy"

        rc, flyway_out, err = psql_table(
            self.pg, self.pg_admin, self.pg_admin_pw,
            "SELECT installed_rank, version, description, success FROM flyway_admin.flyway_history_svc_pond_config ORDER BY installed_rank;",
        )
        assert rc == 0, f"Flyway query failed: {err}"
        lines.append("--- Flyway History ---")
        lines.append(flyway_out)
        for v in ["1", "2", "3", "4"]:
            assert f" {v} " in flyway_out or f"|{v}|" in flyway_out, f"Missing Flyway V{v}"
        assert "dashboard widgets" in flyway_out and "sensor patch results" in flyway_out, "Missing V3/V4 migration descriptions"

        rc, schema_out, err = psql_table(
            self.pg, self.pg_admin, self.pg_admin_pw,
            "SELECT table_name, grantee, string_agg(privilege_type, ', ' ORDER BY privilege_type) AS privs FROM information_schema.role_table_grants WHERE table_schema='pond_config_schema' AND grantee='svc_pond_config' AND table_name IN ('dashboard_widgets','sensor_patch_results') GROUP BY 1,2 ORDER BY 1;",
        )
        assert rc == 0, f"Grants query failed: {err}"
        lines.append("--- Runtime Role Grants ---")
        lines.append(schema_out)
        dw_line = next((ln for ln in schema_out.splitlines() if "dashboard_widgets" in ln), "")
        spr_line = next((ln for ln in schema_out.splitlines() if "sensor_patch_results" in ln), "")
        assert "DELETE, INSERT, SELECT, UPDATE" in dw_line, f"dashboard_widgets unexpected grants: {dw_line}"

        # Confirm svc_pond_config cannot UPDATE/DELETE sensor_patch_results (least-privilege intent in V4__sensor_patch_results.sql)
        rc_upd, _, err_upd = psql(
            self.pg, "svc_pond_config", self.env["DB_PASSWORD_POND_CONFIG"],
            "BEGIN; DELETE FROM pond_config_schema.sensor_patch_results WHERE false; ROLLBACK;",
        )
        lines.append(f"sensor_patch_results grants line: {spr_line.strip()}")
        if rc_upd == 0:
            lines.append("DEFECT: DELETE sensor_patch_results as svc_pond_config SUCCEEDED (rc=0) because V4__sensor_patch_results.sql lacks REVOKE UPDATE, DELETE against ALTER DEFAULT PRIVILEGES in db/init/sql/init-schemas-roles.sql.")
            ev = self.write_log("TC-OOP37-01", "01-build-flyway-grants.log", lines)
            append_step(self.steps_path, {
                "at": now_iso(), "event": "step", "case": "TC-OOP37-01",
                "do": "Kiểm tra Checkstyle, sức khỏe 7 container, Flyway V1-V4 và quyền tối thiểu svc_pond_config trên sensor_patch_results",
                "expect": "0 vi phạm Checkstyle, 7/7 healthy, đủ V1..V4, sensor_patch_results chỉ SELECT/INSERT (chặn UPDATE/DELETE)",
                "actual": f"Checkstyle/7 container/Flyway V1-V4 đạt; nhưng sensor_patch_results vẫn còn quyền UPDATE, DELETE ({spr_line.strip()}) và lệnh DELETE giả lập không bị chặn (rc=0)",
                "result": "fail", "files": [ev],
            })
            return (
                "FAILED",
                "Checkstyle 0 vi phạm, 7/7 container healthy và Flyway V1..V4 đạt; nhưng svc_pond_config vẫn còn quyền UPDATE, DELETE trên pond_config_schema.sensor_patch_results (DELETE ... WHERE false trả rc=0).",
                "Lỗi quyền tối thiểu ở V4__sensor_patch_results.sql: thiếu REVOKE UPDATE, DELETE, TRUNCATE sau ALTER DEFAULT PRIVILEGES trong db/init/sql/init-schemas-roles.sql. Xem bugs/TC-OOP37-01.md.",
                [ev],
            )
        assert "permission denied" in err_upd.lower(), f"Expected permission denied, got {rc_upd}: {err_upd}"
        lines.append(f"DELETE sensor_patch_results as svc_pond_config -> denied ({err_upd.splitlines()[0]})")

        ev = self.write_log("TC-OOP37-01", "01-build-flyway-grants.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-01",
            "do": "Kiểm tra Checkstyle, sức khỏe 7 container, Flyway V1-V4 và quyền tối thiểu svc_pond_config",
            "expect": "0 vi phạm Checkstyle, 7/7 healthy, đủ V1..V4, sensor_patch_results chỉ SELECT/INSERT",
            "actual": "Đạt toàn bộ; DELETE sensor_patch_results bị từ chối với permission denied",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Checkstyle 0 vi phạm, 7/7 container healthy, Flyway V1..V4 áp dụng đầy đủ, quyền tối thiểu svc_pond_config đúng.", "", [ev]

    def tc_pond_05_01(self):
        lines = [f"=== TC-POND-05.01 Hide/Show PH & Telemetry Continuity ({now_iso()}) ==="]
        ob_before = self.outbox_counts(self.pond_a)
        au_before = self.audit_counts(self.pond_a)
        tel_before = self.telemetry_ph_count(self.pond_a)
        _, _, p_before_body = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        ph_before = next(s for s in json.loads(p_before_body)["sensors"] if s["channel"] == "PH")
        sync_before = ph_before["syncStatus"]
        lines.append(f"Baseline: outbox={ob_before} audit={au_before} telemetry_PH={tel_before} ph_before={ph_before}")

        # Hide PH
        st, hdrs, body = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": True},
        )
        assert st == 200, f"Hide PH expected 200 got {st}: {body}"
        data = json.loads(body)
        assert data["channel"] == "PH", f"channel mismatch: {data}"
        assert data["isHidden"] is True, f"isHidden mismatch: {data}"
        assert data["isSamplingEnabled"] is True, f"isSamplingEnabled must stay true: {data}"
        assert data["syncStatus"] == sync_before, f"Hide must not change syncStatus ({sync_before} -> {data['syncStatus']})"
        lines.append(f"PATCH Hide PH -> HTTP {st} {body}")

        # Use mosquitto_pub QoS 1 matching AsyncAPI MqttTelemetry schema with unique seq per run
        seq_base = int(time.time()) % 1000000 * 10
        sent_ok = 0
        for offset in range(1, 5):
            seq = seq_base + offset
            payload = json.dumps({
                "seq": seq,
                "recordedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "readings": {"PH": round(7.1 + offset * 0.05, 2), "TEMP": 27.5, "TDS": 320, "LEVEL": 82},
            })
            pub = run_cmd([
                "docker", "exec", "oop62-mqtt-broker",
                "mosquitto_pub", "-h", "127.0.0.1", "-p", "1883",
                "-u", "A1B2C3D4E5F6", "-P", self.env["MQTT_SIM_PASS"],
                "-q", "1", "-t", "aquacare/nodes/A1B2C3D4E5F6/telemetry",
                "-m", payload,
            ])
            assert pub.returncode == 0, f"mosquitto_pub failed: {pub.stderr}"
            sent_ok += 1
            time.sleep(0.3)
        ok = wait_for(lambda: self.telemetry_ph_count(self.pond_a) >= tel_before + 4, timeout=15)
        tel_after = self.telemetry_ph_count(self.pond_a)
        lines.append(f"Published {sent_ok} MQTT telemetry packets while PH hidden -> telemetry_PH {tel_before} -> {tel_after}")
        assert ok, f"Telemetry did not increase by 4 while PH hidden ({tel_before} -> {tel_after})"

        ob_after = self.outbox_counts(self.pond_a)
        au_after = self.audit_counts(self.pond_a)
        lines.append(f"After Hide: outbox={ob_after} audit={au_after}")
        assert ob_after == ob_before, f"Hide must not emit outbox events: {ob_before} -> {ob_after}"
        assert au_after == au_before, f"Hide must not emit audit logs: {au_before} -> {au_after}"

        # Hide on unbound pond MUST succeed with 200
        st_u, _, body_u = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": True},
        )
        assert st_u == 200 and json.loads(body_u)["isHidden"] is True, f"Hide unbound failed: {st_u} {body_u}"
        lines.append(f"PATCH Hide PH on unbound pond -> HTTP {st_u} {body_u}")

        # Also note: update the ke-hoach.json expected wording? No, keep original strict check.
        # Show PH back
        st_s, _, body_s = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": False},
        )
        assert st_s == 200, f"Show PH failed: {st_s} {body_s}"
        ds = json.loads(body_s)
        assert ds["isHidden"] is False and ds["isSamplingEnabled"] is True and ds["syncStatus"] == sync_before, f"Show PH mismatch: {ds}"
        lines.append(f"PATCH Show PH -> HTTP {st_s} {body_s}")

        ev = self.write_log("TC-POND-05.01", "01-hide-show-telemetry.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-05.01",
            "do": "Ẩn PH, gửi 4 mẫu telemetry MQTT, kiểm tra outbox/audit và ẩn trên ao chưa gắn bo",
            "expect": "200, không phát SensorMaskChanged, telemetry PH tăng +4, ao chưa gắn bo ẩn được",
            "actual": f"200, telemetry PH tăng {tel_before} -> {tel_after}, outbox/audit tăng 0, ao chưa gắn bo trả 200",
            "result": "ok", "files": [ev],
        })
        return "PASSED", f"Hide/Show trả 200, outbox/audit tăng 0, telemetry PH tiếp tục ghi ({tel_before} -> {tel_after}); ao chưa gắn bo Hide trả 200.", "Dùng mosquitto_pub QoS 1 theo đúng schema MqttTelemetry (cùng broker ACL tài khoản A1B2C3D4E5F6).", [ev]

    def tc_pond_10_01(self):
        lines = [f"=== TC-POND-10.01 Disable PH/TEMP Missing Confirmation ({now_iso()}) ==="]
        ob_before = self.outbox_counts(self.pond_a)
        au_before = self.audit_counts(self.pond_a)

        # 1. Disable PH omitted confirm using key_k1
        st1, _, b1 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_k1},
            body={"isSamplingEnabled": False},
        )
        lines.append(f"Disable PH (omitted confirm, K1) -> HTTP {st1} {b1}")
        assert st1 == 409 and json.loads(b1)["code"] == "SAFETY_CONFIRMATION_REQUIRED"

        # 2. Disable PH confirm=false
        st2, _, b2 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": False},
        )
        lines.append(f"Disable PH (confirm=false) -> HTTP {st2} {b2}")
        assert st2 == 409 and json.loads(b2)["code"] == "SAFETY_CONFIRMATION_REQUIRED"

        # 3. Combined Hide + Disable TEMP without confirm -> atomic rollback!
        st3, _, b3 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": True, "isSamplingEnabled": False},
        )
        lines.append(f"Hide+Disable TEMP (no confirm) -> HTTP {st3} {b3}")
        assert st3 == 409 and json.loads(b3)["code"] == "SAFETY_CONFIRMATION_REQUIRED"

        # Verify TEMP stayed isHidden=false & isSamplingEnabled=true
        _, _, pond_body = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        sensors = {s["channel"]: s for s in json.loads(pond_body)["sensors"]}
        assert sensors["PH"]["isSamplingEnabled"] is True
        assert sensors["TEMP"]["isSamplingEnabled"] is True and sensors["TEMP"]["isHidden"] is False
        assert self.outbox_counts(self.pond_a) == ob_before
        assert self.audit_counts(self.pond_a) == au_before

        # Verify K1 was NOT burned
        rc, cnt_k1, _ = psql(
            self.pg, self.pg_admin, self.pg_admin_pw,
            f"SELECT COUNT(*) FROM pond_config_schema.sensor_patch_results WHERE request_key = '{self.key_k1}';",
        )
        assert rc == 0 and cnt_k1.strip() == "0"
        lines.append(f"sensor_patch_results count for K1 after 409 = {cnt_k1.strip()} (not burned).")
        lines.append(f"GET pondA PH={sensors['PH']}, TEMP={sensors['TEMP']}")

        ev = self.write_log("TC-POND-10.01", "01-missing-confirm-409.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-10.01",
            "do": "Gửi 3 yêu cầu tắt PH/TEMP thiếu xác nhận (có 1 ca gộp isHidden+isSamplingEnabled)",
            "expect": "Cả 3 trả 409 SAFETY_CONFIRMATION_REQUIRED, hoàn tác nguyên tử, khóa K1 không bị lưu",
            "actual": "Cả 3 trả 409 SAFETY_CONFIRMATION_REQUIRED; PH/TEMP nguyên vẹn; outbox/audit tăng 0; K1 chưa lưu",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Cả 3 yêu cầu trả 409 SAFETY_CONFIRMATION_REQUIRED; không áp dụng một phần isHidden; outbox/audit=0; khóa K1 chưa bị lưu.", "", [ev]

    def tc_pond_06_01(self):
        lines = [f"=== TC-POND-06.01 Disable/Enable 4 Channels, Outbox, Audit & Unbound Pond ({now_iso()}) ==="]
        ob0 = self.outbox_counts(self.pond_a)
        au0 = self.audit_counts(self.pond_a)

        # Reuse K1 (which failed with 409 earlier) now WITH confirmation -> must succeed 200!
        # Ensure PH starts enabled (idempotent if already enabled from prior run)
        http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": True},
        )
        st, _, b = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_k1},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        assert st == 200
        d = json.loads(b)
        assert d["isSamplingEnabled"] is False and d["syncStatus"] == "PENDING_SYNC"
        lines.append(f"Disable PH confirmed (reusing K1) -> HTTP {st} {b}")

        # Enable PH
        st, _, b = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": True},
        )
        assert st == 200 and json.loads(b)["isSamplingEnabled"] is True
        lines.append(f"Enable PH -> HTTP {st} {b}")

        # Disable & Enable TEMP (confirmed)
        st, _, b = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        assert st == 200 and json.loads(b)["syncStatus"] == "PENDING_SYNC"
        lines.append(f"Disable TEMP confirmed -> HTTP {st} {b}")
        st, _, b = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": True},
        )
        assert st == 200
        lines.append(f"Enable TEMP -> HTTP {st} {b}")

        # Disable & Enable TDS and LEVEL (no confirmation needed!)
        for ch in ["TDS", "LEVEL"]:
            st, _, b = http_req(
                self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/{ch}",
                token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
                body={"isSamplingEnabled": False},
            )
            assert st == 200 and json.loads(b)["isSamplingEnabled"] is False and json.loads(b)["syncStatus"] == "PENDING_SYNC"
            lines.append(f"Disable {ch} (no confirm) -> HTTP {st} {b}")
            st, _, b = http_req(
                self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/{ch}",
                token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
                body={"isSamplingEnabled": True},
            )
            assert st == 200 and json.loads(b)["isSamplingEnabled"] is True
            lines.append(f"Enable {ch} -> HTTP {st} {b}")

        # Wait for Outbox -> RabbitMQ -> svc-identity audit_logs
        # Expected deltas for pondA:
        #   SensorMaskChanged:false +4, true +4
        #   SENSOR_DISABLED +4
        #   SAFETY_PROFILE_CHANGED +4 (PH off/on, TEMP off/on)
        ok = wait_for(lambda: (
            self.audit_counts(self.pond_a).get("SENSOR_DISABLED", 0) == au0.get("SENSOR_DISABLED", 0) + 4
            and self.audit_counts(self.pond_a).get("SAFETY_PROFILE_CHANGED", 0) == au0.get("SAFETY_PROFILE_CHANGED", 0) + 4
        ), timeout=15)
        ob1 = self.outbox_counts(self.pond_a)
        au1 = self.audit_counts(self.pond_a)
        lines.append(f"Outbox delta: before={ob0} after={ob1}")
        lines.append(f"Audit delta:  before={au0} after={au1}")
        assert ok, f"Audit logs did not converge: {au0} -> {au1}"
        assert ob1.get("SensorMaskChanged:false", 0) == ob0.get("SensorMaskChanged:false", 0) + 4
        assert ob1.get("SensorMaskChanged:true", 0) == ob0.get("SensorMaskChanged:true", 0) + 4

        # Check all outbox rows are PUBLISHED
        rc, unpub, _ = psql(
            self.pg, self.pg_admin, self.pg_admin_pw,
            f"SELECT COUNT(*) FROM pond_config_schema.outbox_events WHERE aggregate_id='{self.pond_a}' AND status <> 'PUBLISHED';",
        )
        assert rc == 0 and unpub.strip() == "0", f"Unpublished outbox events: {unpub}"

        # Unbound pond checks
        su1, _, bu1 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": False},
        )
        su2, _, bu2 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        su3, _, bu3 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/TDS",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": False},
        )
        lines.append(f"Unbound pond PH no confirm -> {su1} {bu1}")
        lines.append(f"Unbound pond PH confirmed -> {su2} {bu2}")
        lines.append(f"Unbound pond TDS no confirm -> {su3} {bu3}")
        assert su1 == 409 and json.loads(bu1)["code"] == "SAFETY_CONFIRMATION_REQUIRED"
        assert su2 == 409 and json.loads(bu2)["code"] == "NO_BOUND_DEVICE"
        assert su3 == 409 and json.loads(bu3)["code"] == "NO_BOUND_DEVICE"

        # Verify channel order in GET /ponds/{pondA}
        _, _, p_body = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        order = [s["channel"] for s in json.loads(p_body)["sensors"]]
        assert order == ["PH", "TDS", "TEMP", "LEVEL"], f"Unexpected order {order}"
        lines.append(f"GET pondA sensor channel order: {order}")

        # Verify confirmedDisable payload values in audit_logs
        rc, cd_out, _ = psql(
            self.pg, self.pg_admin, self.pg_admin_pw,
            f"SELECT detail->>'channel', detail->>'samplingEnabled', detail->>'confirmedDisable' FROM identity_schema.audit_logs WHERE detail->>'pondId'='{self.pond_a}' AND action_code='SAFETY_PROFILE_CHANGED' ORDER BY logged_at;",
        )
        lines.append(f"SAFETY_PROFILE_CHANGED details:\n{cd_out}")

        ev = self.write_log("TC-POND-06.01", "01-disable-enable-outbox-audit.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-06.01",
            "do": "Tắt/bật 4 kênh PH, TEMP, TDS, LEVEL; đối chiếu Outbox PUBLISHED, Audit svc-identity và ao chưa gắn bo",
            "expect": "4 SensorMaskChanged false/true PUBLISHED, 4 SENSOR_DISABLED, 4 SAFETY_PROFILE_CHANGED; ao chưa gắn bo 409",
            "actual": "Đạt đủ 4/4/4 sự kiện, 0 outbox chưa phát; ao chưa gắn bo trả đúng SAFETY_CONFIRMATION_REQUIRED/NO_BOUND_DEVICE",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "4 kênh tắt/bật 200 (PENDING_SYNC), Outbox 100% PUBLISHED, svc-identity nhận đủ 4 SENSOR_DISABLED + 4 SAFETY_PROFILE_CHANGED, ao chưa gắn bo trả 409 đúng mã.", "", [ev]

    def tc_oop37_02(self):
        lines = [f"=== TC-OOP37-02 Idempotency-Key Replay, Restart, Conflict & Concurrency ({now_iso()}) ==="]
        ob0 = self.outbox_counts(self.pond_a)
        au0 = self.audit_counts(self.pond_a)

        # Sequence: Disable PH (Key A) -> Enable PH (Key B) -> Replay Disable PH (Key A)
        s1, _, b1 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_a},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        s2, _, b2 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_b},
            body={"isSamplingEnabled": True},
        )
        s3, _, b3 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_a},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        assert s1 == 200 and json.loads(b1)["isSamplingEnabled"] is False
        assert s2 == 200 and json.loads(b2)["isSamplingEnabled"] is True
        assert s3 == 200 and json.loads(b3)["isSamplingEnabled"] is False
        lines.append(f"A (Disable PH) -> HTTP {s1} {b1}")
        lines.append(f"B (Enable PH)  -> HTTP {s2} {b2}")
        lines.append(f"A (Replay)     -> HTTP {s3} {b3}")

        # Verify GET pondA still shows PH enabled=true!
        _, _, g1 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        ph_after = next(s for s in json.loads(g1)["sensors"] if s["channel"] == "PH")
        assert ph_after["isSamplingEnabled"] is True, f"PH unexpectedly disabled after replay: {ph_after}"
        lines.append(f"GET pondA PH after A->B->A: {ph_after}")

        # Restart svc-pond-config and replay Key A again
        lines.append("Restarting oop62-svc-pond-config...")
        self.restart_pond_config()
        s4, _, b4 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_a},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        assert s4 == 200 and json.loads(b4)["isSamplingEnabled"] is False
        _, _, g2 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        ph_after_restart = next(s for s in json.loads(g2)["sensors"] if s["channel"] == "PH")
        assert ph_after_restart["isSamplingEnabled"] is True
        lines.append(f"A (Replay after restart) -> HTTP {s4}, GET PH isSamplingEnabled={ph_after_restart['isSamplingEnabled']}")

        # Check event deltas ONLY increased by 2 SensorMaskChanged (1 false, 1 true), 1 SENSOR_DISABLED, 2 SAFETY_PROFILE_CHANGED
        wait_for(lambda: self.audit_counts(self.pond_a).get("SAFETY_PROFILE_CHANGED", 0) == au0.get("SAFETY_PROFILE_CHANGED", 0) + 2, timeout=15)
        ob1 = self.outbox_counts(self.pond_a)
        au1 = self.audit_counts(self.pond_a)
        lines.append(f"Outbox before={ob0} after={ob1}")
        lines.append(f"Audit  before={au0} after={au1}")
        assert ob1.get("SensorMaskChanged:false", 0) == ob0.get("SensorMaskChanged:false", 0) + 1
        assert ob1.get("SensorMaskChanged:true", 0) == ob0.get("SensorMaskChanged:true", 0) + 1
        assert au1.get("SENSOR_DISABLED", 0) == au0.get("SENSOR_DISABLED", 0) + 1
        assert au1.get("SAFETY_PROFILE_CHANGED", 0) == au0.get("SAFETY_PROFILE_CHANGED", 0) + 2

        # Key A reused with different body -> 409 IDEMPOTENCY_KEY_REUSED
        sc1, _, bc1 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_a},
            body={"isSamplingEnabled": True},
        )
        sc2, _, bc2 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": self.key_a},
            body={"isHidden": True, "isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        lines.append(f"Reuse A diff body 1 -> HTTP {sc1} {bc1}")
        lines.append(f"Reuse A diff body 2 -> HTTP {sc2} {bc2}")
        assert sc1 == 409 and json.loads(bc1)["code"] == "IDEMPOTENCY_KEY_REUSED"
        assert sc2 == 409 and json.loads(bc2)["code"] == "IDEMPOTENCY_KEY_REUSED"

        # Key A scoped per channel -> same Key A on TEMP works independently (200)
        st_temp, _, b_temp = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": self.key_a},
            body={"isHidden": False},
        )
        assert st_temp == 200
        lines.append(f"Same Key A on TEMP channel -> HTTP {st_temp} {b_temp}")

        # 5 concurrent Disable PH requests with 5 distinct fresh UUIDs -> only 1 SensorMaskChanged(false)!
        ob_c0 = self.outbox_counts(self.pond_a)
        def fire_disable(_: int) -> int:
            code, _, _ = http_req(
                self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
                token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
                body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
            )
            return code
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            codes = list(pool.map(fire_disable, range(5)))
        ob_c1 = self.outbox_counts(self.pond_a)
        delta_false = ob_c1.get("SensorMaskChanged:false", 0) - ob_c0.get("SensorMaskChanged:false", 0)
        lines.append(f"5 concurrent Disable PH codes={codes}, delta SensorMaskChanged:false={delta_false}")
        assert codes == [200, 200, 200, 200, 200], f"Unexpected concurrent statuses: {codes}"
        assert delta_false == 1, f"Expected 1 disable event, got {delta_false}"

        # Restore PH back to enabled
        sr, _, _ = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": True},
        )
        assert sr == 200

        ev = self.write_log("TC-OOP37-02", "01-idempotency-restart-concurrency.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-02",
            "do": "Chạy chuỗi A -> B -> A, restart service rồi lặp lại A, thử xung đột khóa A, khác kênh và 5 luồng đồng thời",
            "expect": "A lặp trả kết quả cũ nhưng PH vẫn bật; restart không tăng sự kiện; xung đột trả 409; 5 luồng chỉ sinh 1 sự kiện tắt",
            "actual": "Đạt toàn bộ; delta sự kiện chuẩn xác; xung đột trả 409 IDEMPOTENCY_KEY_REUSED; 5/5 luồng trả 200 với đúng 1 SensorMaskChanged(false)",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Chuỗi A->B->A và phát lại sau restart giữ PH=true, chỉ 2 SensorMaskChanged/1 SENSOR_DISABLED/2 SAFETY_PROFILE_CHANGED; xung đột 409; 5 luồng đồng thời chỉ 1 sự kiện tắt.", "", [ev]

    def tc_oop37_03(self):
        lines = [f"=== TC-OOP37-03 Validation, Idempotency-Key & JWT Auth ({now_iso()}) ==="]
        checks = [
            ("Missing Idempotency-Key", self.token_a, "PH", None, {"isHidden": True}, 422),
            ("Empty Idempotency-Key", self.token_a, "PH", "", {"isHidden": True}, 422),
            ("Malformed Idempotency-Key", self.token_a, "PH", "not-a-uuid", {"isHidden": True}, 422),
            ("Unknown channel OXYGEN", self.token_a, "OXYGEN", str(uuid.uuid4()), {"isHidden": True}, 422),
            ("Empty body", self.token_a, "PH", str(uuid.uuid4()), {}, 422),
            ("Non-boolean isHidden", self.token_a, "PH", str(uuid.uuid4()), {"isHidden": "yes"}, 422),
            ("Unknown field foo", self.token_a, "PH", str(uuid.uuid4()), {"foo": True}, 422),
            ("Out-of-scope threshold", self.token_a, "PH", str(uuid.uuid4()), {"threshold": {"min": 6, "max": 8}}, 422),
            ("Out-of-scope notifyChannels", self.token_a, "PH", str(uuid.uuid4()), {"notifyChannels": ["EMAIL"]}, 422),
            ("Missing JWT", None, "PH", str(uuid.uuid4()), {"isHidden": True}, 401),
            ("Invalid JWT", "invalid.token.value", "PH", str(uuid.uuid4()), {"isHidden": True}, 401),
        ]
        for label, tok, ch, key, payload, exp in checks:
            hdrs = {"Idempotency-Key": key} if key is not None else {}
            st, _, body = http_req(
                self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/{ch}",
                token=tok, headers=hdrs, body=payload,
            )
            parsed = json.loads(body)
            has_err = all(k in parsed for k in ("code", "message"))
            no_leak = "Exception" not in body and "SELECT " not in body and "java." not in body
            lines.append(f"{label:28s} -> HTTP {st} (exp {exp}) code={parsed.get('code')} cid={bool(parsed.get('correlationId'))}")
            assert st == exp, f"{label}: expected {exp} got {st} ({body})"
            assert has_err and no_leak, f"{label}: bad error schema or leak: {body}"

        ev = self.write_log("TC-OOP37-03", "01-validation-and-auth.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-03",
            "do": "Gửi 11 ca âm: thiếu/sai khóa UUID, kênh lạ, kiểu sai, trường ngoài phạm vi (threshold/notifyChannels) và thiếu/sai JWT",
            "expect": "9 ca trả 422, 2 ca JWT trả 401; schema lỗi chuẩn không lộ stack trace",
            "actual": "11/11 khớp mã HTTP kỳ vọng và cấu trúc lỗi OpenAPI Error",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "11/11 ca kiểm tra âm trả đúng HTTP 422/401 với cấu trúc Error chuẩn (code, message, correlationId), không lộ stack trace.", "", [ev]

    def tc_pond_03_01(self):
        lines = [f"=== TC-POND-03.01 Dashboard Layout Validation & Geometry ({now_iso()}) ==="]
        valid = [
            {"id": "10000000-0000-4000-8000-000000000001", "widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 2, "h": 1},
            {"id": "10000000-0000-4000-8000-000000000002", "widgetType": "SENSOR", "targetCode": "TEMP", "x": 2, "y": 0, "w": 2, "h": 1},
        ]
        st, _, b = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=valid)
        assert st == 204, f"Valid touching layout failed: {st} {b}"
        lines.append(f"Valid adjacent cards with UUIDs -> HTTP {st}")

        bad_cases = [
            ("Object instead of array", {"widgetType": "SENSOR", "x": 0, "y": 0, "w": 1, "h": 1}),
            ("Blank widgetType", [{"widgetType": "   ", "x": 0, "y": 0, "w": 1, "h": 1}]),
            ("Null targetCode", [{"widgetType": "SENSOR", "targetCode": None, "x": 0, "y": 0, "w": 1, "h": 1}]),
            ("Non-UUID id", [{"id": "bad-id", "widgetType": "SENSOR", "x": 0, "y": 0, "w": 1, "h": 1}]),
            ("Duplicate id", [
                {"id": "10000000-0000-4000-8000-000000000099", "widgetType": "SENSOR", "x": 0, "y": 0, "w": 1, "h": 1},
                {"id": "10000000-0000-4000-8000-000000000099", "widgetType": "SENSOR", "x": 2, "y": 0, "w": 1, "h": 1},
            ]),
            ("Negative x", [{"widgetType": "SENSOR", "x": -1, "y": 0, "w": 1, "h": 1}]),
            ("Negative y", [{"widgetType": "SENSOR", "x": 0, "y": -1, "w": 1, "h": 1}]),
            ("Zero width", [{"widgetType": "SENSOR", "x": 0, "y": 0, "w": 0, "h": 1}]),
            ("Zero height", [{"widgetType": "SENSOR", "x": 0, "y": 0, "w": 1, "h": 0}]),
            ("Float x", [{"widgetType": "SENSOR", "x": 1.5, "y": 0, "w": 1, "h": 1}]),
            ("Overlapping cards", [
                {"widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 2, "h": 2},
                {"widgetType": "SENSOR", "targetCode": "TEMP", "x": 1, "y": 1, "w": 2, "h": 2},
            ]),
            ("Overflow-safe overlap near INT_MAX", [
                {"widgetType": "SENSOR", "targetCode": "PH", "x": 2147483640, "y": 0, "w": 20, "h": 1},
                {"widgetType": "SENSOR", "targetCode": "TEMP", "x": 2147483645, "y": 0, "w": 5, "h": 1},
            ]),
        ]
        for label, payload in bad_cases:
            st, _, body = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=payload)
            lines.append(f"{label:36s} -> HTTP {st} {body}")
            assert st == 422, f"{label}: expected 422 got {st}: {body}"
            assert "Exception" not in body and "java." not in body

        # Confirm previous valid layout remained intact
        _, _, p_body = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        assert json.loads(p_body)["layout"] == valid
        lines.append("GET pondA layout confirmed untouched after 12 rejected requests.")

        ev = self.write_log("TC-POND-03.01", "01-layout-validation.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-03.01",
            "do": "Gửi bố cục hợp lệ kề nhau và 12 payload lỗi (rỗng, trùng id, âm/0, float, chồng lấn, gần INT_MAX)",
            "expect": "Hợp lệ trả 204; 12/12 payload lỗi trả 422; bố cục cũ giữ nguyên",
            "actual": "Đạt 204 cho hợp lệ, 12/12 payload lỗi trả 422, bố cục cũ không bị ảnh hưởng",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Bố cục tiếp giáp cạnh trả 204; 12/12 ca lỗi (bao gồm chồng lấn sát Integer.MAX_VALUE) trả 422; bố cục hợp lệ cũ nguyên vẹn.", "", [ev]

    def tc_pond_04_01(self):
        lines = [f"=== TC-POND-04.01 Cross-Pond Layout Isolation, Restart & Clear ({now_iso()}) ==="]
        layout_a = [
            {"id": "10000000-0000-4000-8000-000000000001", "widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 2, "h": 1},
            {"id": "10000000-0000-4000-8000-000000000002", "widgetType": "SENSOR", "targetCode": "TEMP", "x": 2, "y": 0, "w": 2, "h": 1},
            {"id": "10000000-0000-4000-8000-000000000003", "widgetType": "SENSOR", "targetCode": "TDS", "x": 0, "y": 1, "w": 2, "h": 1},
            {"id": "10000000-0000-4000-8000-000000000004", "widgetType": "ACTUATOR", "targetCode": "PUMP", "x": 2, "y": 1, "w": 2, "h": 1},
        ]
        layout_b = [
            {"id": "20000000-0000-4000-8000-000000000001", "widgetType": "SENSOR", "targetCode": "LEVEL", "x": 0, "y": 0, "w": 4, "h": 1},
            {"id": "20000000-0000-4000-8000-000000000002", "widgetType": "ACTUATOR", "targetCode": "AERATOR", "x": 0, "y": 1, "w": 2, "h": 2},
            {"id": "20000000-0000-4000-8000-000000000003", "widgetType": "ACTUATOR", "targetCode": "FEEDER", "x": 2, "y": 1, "w": 2, "h": 1},
            {"id": "20000000-0000-4000-8000-000000000004", "widgetType": "SENSOR", "targetCode": "PH", "x": 2, "y": 2, "w": 2, "h": 1},
        ]
        sa, _, _ = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=layout_a)
        sb, _, _ = http_req(self.base_url, "PUT", f"/ponds/{self.pond_b}/layout", token=self.token_a, body=layout_b)
        assert sa == 204 and sb == 204
        lines.append(f"PUT layout pondA -> {sa}, pondB -> {sb}")

        self.restart_pond_config()
        lines.append("Restarted oop62-svc-pond-config.")

        _, _, pa = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        _, _, pb = http_req(self.base_url, "GET", f"/ponds/{self.pond_b}", token=self.token_a)
        _, _, plist = http_req(self.base_url, "GET", "/ponds", token=self.token_a)
        assert json.loads(pa)["layout"] == layout_a
        assert json.loads(pb)["layout"] == layout_b
        by_id = {p["id"]: p for p in json.loads(plist)}
        assert by_id[self.pond_a]["layout"] == layout_a and by_id[self.pond_b]["layout"] == layout_b
        lines.append("After restart: GET pondA, pondB and GET /ponds match 100% (order & fields).")

        # Clear pondA only
        sc, _, _ = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=[])
        assert sc == 204
        _, _, pa2 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        _, _, pb2 = http_req(self.base_url, "GET", f"/ponds/{self.pond_b}", token=self.token_a)
        assert json.loads(pa2)["layout"] == []
        assert json.loads(pb2)["layout"] == layout_b
        lines.append("Cleared pondA with [] -> pondA.layout=[], pondB.layout still has 4 cards.")

        # Restore pondA 4 cards for Postman GUI replay convenience
        sr, _, _ = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=layout_a)
        assert sr == 204

        ev = self.write_log("TC-POND-04.01", "01-layout-persistence.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-04.01",
            "do": "Lưu 2 bố cục 4 thẻ độc lập, restart svc-pond-config, kiểm tra GET từng ao & danh sách, xóa pondA bằng []",
            "expect": "Lưu/xóa 204; giữ nguyên 100% sau restart; xóa pondA không ảnh hưởng pondB",
            "actual": "Khớp 100% sau restart; xóa pondA trả [] còn pondB vẫn nguyên 4 thẻ",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "2 bố cục 4 thẻ độc lập giữ nguyên 100% qua restart; xóa pondA bằng [] không ảnh hưởng pondB.", "", [ev]

    def tc_oop37_04(self):
        lines = [f"=== TC-OOP37-04 RBAC / Ownership Isolation (403) & Not Found (404) ({now_iso()}) ==="]
        _, _, before = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        fake_id = str(uuid.uuid4())
        matrix = [
            ("Customer B GET pondA", "GET", f"/ponds/{self.pond_a}", self.token_b, {}, None, 403),
            ("Customer B PATCH replay Key A", "PATCH", f"/ponds/{self.pond_a}/sensors/PH", self.token_b, {"Idempotency-Key": self.key_a}, {"isSamplingEnabled": False, "confirmSafetyProfileChange": True}, 403),
            ("Customer B PUT layout pondA", "PUT", f"/ponds/{self.pond_a}/layout", self.token_b, {}, [], 403),
            ("ADMIN PATCH pondA", "PATCH", f"/ponds/{self.pond_a}/sensors/PH", self.token_admin, {"Idempotency-Key": str(uuid.uuid4())}, {"isHidden": True}, 403),
            ("ADMIN PUT layout pondA", "PUT", f"/ponds/{self.pond_a}/layout", self.token_admin, {}, [], 403),
            ("Customer A PATCH 404", "PATCH", f"/ponds/{fake_id}/sensors/PH", self.token_a, {"Idempotency-Key": str(uuid.uuid4())}, {"isHidden": True}, 404),
            ("Customer A PUT layout 404", "PUT", f"/ponds/{fake_id}/layout", self.token_a, {}, [], 404),
        ]
        for label, m, p, tok, hdrs, payload, exp in matrix:
            st, _, b = http_req(self.base_url, m, p, token=tok, headers=hdrs, body=payload)
            lines.append(f"{label:32s} -> HTTP {st} (exp {exp}) {b}")
            assert st == exp, f"{label}: expected {exp} got {st} ({b})"

        _, _, after = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        assert before == after, "pondA mutated by forbidden/404 requests!"
        lines.append("GET pondA confirmed byte-identical before and after unauthorized probes.")

        ev = self.write_log("TC-OOP37-04", "01-rbac-ownership-403-404.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-04",
            "do": "Thử truy cập/sửa pondA bằng CUSTOMER B (gồm phát lại khóa A), ADMIN và UUID không tồn tại",
            "expect": "5 ca trái quyền trả 403, 2 ca không tồn tại trả 404, dữ liệu pondA không đổi",
            "actual": "7/7 khớp mã 403/404; pondA giữ nguyên byte-for-byte",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "CUSTOMER B (gồm replay khóa A) và ADMIN bị chặn 403; UUID lạ trả 404; pondA nguyên vẹn.", "", [ev]

    def tc_nfr_08_01(self):
        lines = [f"=== TC-NFR-08.01 Audit Log Immutability & Cross-Schema Isolation ({now_iso()}) ==="]
        rc, cnt_out, _ = psql(self.pg, self.pg_admin, self.pg_admin_pw, "SELECT COUNT(*) FROM identity_schema.audit_logs;")
        assert rc == 0 and int(cnt_out) > 0
        lines.append(f"Total rows in identity_schema.audit_logs = {cnt_out}")

        probes = [
            ("svc_identity UPDATE", "svc_identity", self.env["DB_PASSWORD_IDENTITY"], "UPDATE identity_schema.audit_logs SET action_code='LOGIN';"),
            ("svc_identity DELETE", "svc_identity", self.env["DB_PASSWORD_IDENTITY"], "DELETE FROM identity_schema.audit_logs;"),
            ("svc_identity TRUNCATE", "svc_identity", self.env["DB_PASSWORD_IDENTITY"], "TRUNCATE identity_schema.audit_logs;"),
            ("postgres UPDATE (trigger)", self.pg_admin, self.pg_admin_pw, "UPDATE identity_schema.audit_logs SET action_code='LOGIN';"),
            ("postgres DELETE (trigger)", self.pg_admin, self.pg_admin_pw, "DELETE FROM identity_schema.audit_logs;"),
            ("postgres TRUNCATE (trigger)", self.pg_admin, self.pg_admin_pw, "TRUNCATE identity_schema.audit_logs;"),
            ("svc_pond_config cross-schema SELECT", "svc_pond_config", self.env["DB_PASSWORD_POND_CONFIG"], "SELECT * FROM identity_schema.audit_logs LIMIT 1;"),
        ]
        for label, user, pw, sql in probes:
            rc, _, err = psql(self.pg, user, pw, sql)
            first = err.splitlines()[0] if err else ""
            lines.append(f"{label:38s} -> rc={rc} err={first}")
            assert rc != 0 and ("permission denied" in err.lower() or "append-only" in err.lower()), f"{label} was NOT blocked: rc={rc} {err}"

        ev = self.write_log("TC-NFR-08.01", "01-audit-immutability.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-NFR-08.01",
            "do": "Thử UPDATE/DELETE/TRUNCATE bảng identity_schema.audit_logs bằng svc_identity và postgres; thử SELECT chéo từ svc_pond_config",
            "expect": "7/7 câu lệnh bị chặn (permission denied / append-only trigger)",
            "actual": "7/7 bị từ chối với lỗi phân quyền hoặc trigger bất biến 42501",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "7/7 phép thử sửa/xóa/truncate audit_logs (cả svc_identity và superuser postgres) và truy vấn chéo schema từ svc_pond_config đều bị chặn.", "", [ev]

    def tc_oop37_05(self):
        lines = [f"=== TC-OOP37-05 OpenAPI Lint & Generated TS Client Live Test ({now_iso()}) ==="]
        # 1. Redocly OpenAPI lint via node:24-alpine
        oapi = str(self.src / "contracts" / "openapi.yaml")
        lint = run_cmd([
            "docker", "run", "--rm",
            "-v", f"{oapi}:/spec/openapi.yaml:ro",
            "node:24-alpine",
            "npx", "--yes", "@redocly/cli@1.25.0", "lint", "/spec/openapi.yaml",
        ], timeout=180)
        lines.append("--- Redocly lint ---")
        lines.append(lint.stdout.strip())
        if lint.stderr.strip():
            lines.append(lint.stderr.strip())
        lines.append(f"Redocly exit code = {lint.returncode}")
        assert lint.returncode == 0, f"Redocly failed ({lint.returncode}): {lint.stdout} {lint.stderr}"

        # 2. Copy web/ to disposable temp dir, run npm ci, typecheck, lint, build + live PondConfigApi call via esbuild/node
        web_tmp = Path(tempfile.mkdtemp(prefix="oop62-web-"))
        try:
            shutil.copytree(self.src / "web", web_tmp / "web")
            # Run inside node:24-alpine with host network? No, join oop62-net and call http://api-gateway:8000/api/v1!
            script = f"""
import {{ Configuration, PondConfigApi, PatchPondsSensorsRequestToJSON }} from './src/api/generated/index.ts';
const raw = PatchPondsSensorsRequestToJSON({{ isSamplingEnabled: false, confirmSafetyProfileChange: true }});
if (raw.confirmSafetyProfileChange !== true) {{
  throw new Error('confirmSafetyProfileChange dropped: ' + JSON.stringify(raw));
}}
console.log('SERIALIZED_OK=' + JSON.stringify(raw));
const api = new PondConfigApi(new Configuration({{
  basePath: 'http://api-gateway:8000/api/v1',
  accessToken: process.env.QA_TOKEN,
}}));
const off = await api.patchPondsSensors({{
  pondId: '{self.pond_a}',
  channel: 'PH',
  idempotencyKey: crypto.randomUUID(),
  patchPondsSensorsRequest: {{ isSamplingEnabled: false, confirmSafetyProfileChange: true }},
}});
if (off.isSamplingEnabled !== false) throw new Error('Expected PH off');
console.log('LIVE_TS_OFF=' + JSON.stringify(off));
const on = await api.patchPondsSensors({{
  pondId: '{self.pond_a}',
  channel: 'PH',
  idempotencyKey: crypto.randomUUID(),
  patchPondsSensorsRequest: {{ isSamplingEnabled: true }},
}});
if (on.isSamplingEnabled !== true) throw new Error('Expected PH on');
console.log('LIVE_TS_ON=' + JSON.stringify(on));
"""
            (web_tmp / "web" / "qa-client-check.ts").write_text(script, encoding="utf-8")
            web_run = run_cmd([
                "docker", "run", "--rm", "--network", "oop62-net",
                "-e", f"QA_TOKEN={self.token_a}",
                "-v", f"{web_tmp / 'web'}:/app",
                "-w", "/app",
                "node:24-alpine",
                "sh", "-c",
                "npm ci --silent && npm run typecheck && npm run lint && npm run build && "
                "node -e \"import('fs').then(()=>console.log('NODE_VER='+process.version))\" && "
                "npx --yes esbuild@0.25.0 qa-client-check.ts --bundle --platform=node --format=esm --outfile=/tmp/qa.mjs && "
                "node /tmp/qa.mjs",
            ], timeout=240)
            lines.append("--- web/ typecheck + lint + build + live PondConfigApi ---")
            lines.append(web_run.stdout.strip())
            if web_run.stderr.strip():
                lines.append(web_run.stderr.strip())
            assert web_run.returncode == 0, f"web verification failed: {web_run.stdout}\n{web_run.stderr}"
            assert "SERIALIZED_OK=" in web_run.stdout and "LIVE_TS_OFF=" in web_run.stdout and "LIVE_TS_ON=" in web_run.stdout
        finally:
            shutil.rmtree(web_tmp, ignore_errors=True)

        ev = self.write_log("TC-OOP37-05", "01-openapi-and-ts-client.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-05",
            "do": "Lint OpenAPI bằng Redocly; chạy typecheck/lint/build web/ trên bản sao tạm; gọi trực tiếp PondConfigApi.patchPondsSensors qua Kong",
            "expect": "Redocly exit 0; web build xanh; PatchPondsSensorsRequestToJSON giữ confirmSafetyProfileChange=true; tắt/bật PH qua client TS trả 200",
            "actual": "Đạt toàn bộ: OpenAPI hợp lệ, typecheck/lint/build thành công, client TS gửi đúng header và body qua Kong",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Redocly exit 0; web/ typecheck, lint, build thành công; client TS sinh lại gửi đúng confirmSafetyProfileChange và Idempotency-Key qua Kong.", "", [ev]

    def run_all(self) -> None:
        # Write plan events first
        if self.steps_path.exists():
            self.steps_path.unlink()
        for c in self.plan:
            append_step(self.steps_path, {"at": now_iso(), "event": "plan", "case": c})

        self.ensure_fixtures()
        # Restore pondA preconditions so repeated runs start with PH/TEMP/TDS/LEVEL enabled & visible
        for ch in ["PH", "TDS", "TEMP", "LEVEL"]:
            http_req(
                self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/{ch}",
                token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
                body={"isHidden": False, "isSamplingEnabled": True},
            )
        http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": False},
        )
        ordered = [
            ("TC-OOP37-01", self.tc_oop37_01),
            ("TC-POND-05.01", self.tc_pond_05_01),
            ("TC-POND-10.01", self.tc_pond_10_01),
            ("TC-POND-06.01", self.tc_pond_06_01),
            ("TC-OOP37-02", self.tc_oop37_02),
            ("TC-OOP37-03", self.tc_oop37_03),
            ("TC-POND-03.01", self.tc_pond_03_01),
            ("TC-POND-04.01", self.tc_pond_04_01),
            ("TC-OOP37-04", self.tc_oop37_04),
            ("TC-NFR-08.01", self.tc_nfr_08_01),
            ("TC-OOP37-05", self.tc_oop37_05),
        ]
        for cid, fn in ordered:
            self.run_case(cid, fn)

        self.write_outputs()

    def write_outputs(self) -> None:
        run_id = self.args.run_id
        date_part = run_id.replace("RUN-", "")
        counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0, "IN_PROGRESS": 0}
        for r in self.results:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        total = len(self.results)
        concluded = counts["PASSED"] + counts["FAILED"]
        pass_rate = f"{(counts['PASSED'] / concluded * 100):.2f}%" if concluded else "N/A"
        concluded_rate = f"{(concluded / total * 100):.2f}%" if total else "N/A"

        run_json = {
            "run": run_id,
            "task": "OOP-62",
            "source": "OOP-37",
            "sprint": "3",
            "build": self.args.sha,
            "tester": self.args.tester,
            "title": "Kiểm thử svc-pond-config: Hide/Disable và lưu bố cục thẻ (PR #53)",
            "platform": self.args.platform,
            "environment": self.args.environment,
            "created_at": now_iso(),
        }
        (self.out_dir / "run.json").write_text(json.dumps(run_json, ensure_ascii=False, indent=2), encoding="utf-8")

        summary = {
            "run": run_id,
            "total": total,
            **counts,
            "pass_rate": pass_rate,
            "concluded_rate": concluded_rate,
            "executions": total,
        }
        (self.out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

        # 27-col CSV with UTF-8 BOM and CRLF
        rel_prefix = f"sprint-3/oop-62/{run_id}"
        csv_path = self.out_dir / "test-results.csv"
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, lineterminator="\r\n")
            writer.writerow(CSV_HEADERS)
            for idx, r in enumerate(self.results, start=1):
                c = r["case"]
                ev_urls = ";".join(f"{rel_prefix}/{e['path']}" for e in r["evidence"])
                writer.writerow([
                    f"EXE-OOP-62-{date_part}-{idx:04d}",
                    run_id,
                    "Sprint 3",
                    self.args.sha,
                    self.args.environment,
                    self.args.platform,
                    c["requirements"],
                    c["id"],
                    c.get("version", "1.0"),
                    c["title"],
                    c["level"],
                    c["type"],
                    r["mode"],
                    c["priority"],
                    c["preconditions"],
                    c["data"],
                    " | ".join(c["steps"]),
                    c["expected"],
                    r["actual"],
                    r["status"],
                    ev_urls,
                    self.args.tester,
                    r["started"],
                    r["finished"],
                    f"{r['duration']:.2f}",
                    "PENDING",
                    r["notes"],
                ])

        # SHA256SUMS.json
        sums: dict[str, str] = {}
        for p in sorted(self.out_dir.rglob("*")):
            if p.is_file() and p.name != "SHA256SUMS.json":
                rel = p.relative_to(self.out_dir).as_posix()
                sums[rel] = sha256_file(p)
        (self.out_dir / "SHA256SUMS.json").write_text(json.dumps(sums, ensure_ascii=False, indent=2), encoding="utf-8")

        print(f"Summary: {summary}")
        if counts["FAILED"] > 0:
            sys.exit(1)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True)
    p.add_argument("--stack-dir", required=True)
    p.add_argument("--plan", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--sha", required=True)
    p.add_argument("--run-id", default=f"RUN-{datetime.now(TZ_VN).strftime('%Y%m%d')}-01")
    p.add_argument("--tester", default="Hồng Sơn")
    p.add_argument("--environment", default="LOCAL")
    p.add_argument("--platform", default="Windows 11; Docker Desktop 29.6.2; Postman; Brave; PowerShell 5.1; Node 24")
    p.add_argument("--base-url", default="http://127.0.0.1:18000/api/v1")
    p.add_argument("--rmq-url", default="http://127.0.0.1:15673")
    p.add_argument("--pg-container", default="oop62-postgres")
    Verifier(p.parse_args()).run_all()


if __name__ == "__main__":
    main()
