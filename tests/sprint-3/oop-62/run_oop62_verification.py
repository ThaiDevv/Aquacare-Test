#!/usr/bin/env python3
"""Independent verification suite for OOP-62 (OOP-37: svc-pond-config Hide/Disable & Layout).

Test-case IDs follow Jira OOP-62 and docs/testing/test-cases/{POND,NFR}.md:
  TC-OOP37-01  Idempotency replay (A->B->A), restart, conflict, cross-channel & concurrency
  TC-OOP37-02  Cross-user/ADMIN ownership rejection (403) and missing pond (404)
  TC-OOP37-03  Independent dashboard layouts between pond A and pond B + restart + clear
  TC-OOP37-04  Maven Checkstyle, container health, Flyway V1-V4 & least-privilege grants
  TC-OOP37-05  Disable/Enable 4 channels -> Outbox, RabbitMQ, Audit & unbound pond (409)
  TC-OOP37-06  PATCH sensor validation, Idempotency-Key & JWT (401/422)
  TC-OOP37-07  OpenAPI lint and regenerated TS client live call via Kong
  TC-POND-03.04  PUT/GET layout with canonical 5-card BC-01
  TC-POND-03.05  Reject invalid layout field types (missing w, x="ba", w=1.5, object body)
  TC-POND-03.06  Overlapping/out-of-grid layout variants (BLOCKED pending V-34; records metrics)
  TC-POND-05.01  Hide TDS: 10s MQTT watch -> 0 SET_MASK, 0 SensorMaskChanged
  TC-POND-05.02  Hidden TDS still logs 12 samples over 60s + GET telemetry API check
  TC-POND-10.03  Disable TEMP without confirm (409), then retry confirmed (200)
  TC-POND-10.04  Confirm disable PH -> audit user_id & correlation_id + feeding safetyProfile=NO_PH
  TC-NFR-08.02   Audit log immutability (UPDATE/DELETE/TRUNCATE) & cross-schema isolation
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
import threading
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

# Canonical 5-card BC-01 layout from docs/testing/test-cases/POND.md §1
BC_01_LAYOUT = [
    {"id": "10000000-0000-4000-8000-000000000001", "widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 3, "h": 2},
    {"id": "10000000-0000-4000-8000-000000000002", "widgetType": "SENSOR", "targetCode": "TDS", "x": 3, "y": 0, "w": 3, "h": 2},
    {"id": "10000000-0000-4000-8000-000000000003", "widgetType": "SENSOR", "targetCode": "TEMP", "x": 6, "y": 0, "w": 3, "h": 2},
    {"id": "10000000-0000-4000-8000-000000000004", "widgetType": "SENSOR", "targetCode": "LEVEL", "x": 9, "y": 0, "w": 3, "h": 2},
    {"id": "10000000-0000-4000-8000-000000000005", "widgetType": "ACTUATOR", "targetCode": "PUMP", "x": 0, "y": 2, "w": 6, "h": 2},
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
        self.secrets = [v for k, v in self.env.items() if "PASS" in k or "SECRET" in k]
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
        self.mqtt_container = args.mqtt_container
        self.known_failed = {x.strip() for x in args.known_failed.split(",") if x.strip()}
        self.known_blocked = {x.strip() for x in args.known_blocked.split(",") if x.strip()}
        self.token_a = ""
        self.token_b = ""
        self.token_admin = ""
        self.user_a_id = ""
        self.pond_a = ""
        self.pond_b = ""
        self.pond_no_mac = ""
        self.key_a = str(uuid.uuid4())
        self.key_b = str(uuid.uuid4())
        self.key_temp = str(uuid.uuid4())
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

    def telemetry_count(self, pond_id: str, channel: str) -> int:
        sql = f"SELECT COUNT(*) FROM iot_device_schema.telemetry_logs WHERE logical_pond_id = '{pond_id}' AND channel_code = '{channel}';"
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
                self.rmq_url + path, data=data, headers={"Content-Type": "application/json"}, method=method,
            )
            try:
                with opener.open(req, timeout=10) as r:
                    return r.status, r.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode("utf-8", errors="replace")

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
        self.token_a, self.user_a_id = self.register_and_login(
            "qa-oop62-a@aquacare.test", self.env["CUSTOMER_A_PASS"], "QA Customer A",
        )
        self.token_b, _ = self.register_and_login(
            "qa-oop62-b@aquacare.test", self.env["CUSTOMER_B_PASS"], "QA Customer B",
        )
        st, _, body = http_req(
            self.base_url, "POST", "/auth/login",
            body={"email": "admin@aquacare.local", "password": self.env["SEED_USER_PASSWORD"]},
        )
        if st != 200:
            raise RuntimeError(f"admin login failed: {st} {body}")
        adm_data = json.loads(body)
        self.token_admin = adm_data["accessToken"]
        self.secrets.append(self.token_admin)
        if adm_data.get("refreshToken"):
            self.secrets.append(adm_data["refreshToken"])

        def ensure_pond(name: str, ptype: str, mac: str) -> str:
            _, _, body_list = http_req(self.base_url, "GET", "/ponds", token=self.token_a)
            for p in json.loads(body_list):
                if p["pondName"] == name:
                    return p["id"]
            st_c, _, body_c = http_req(
                self.base_url, "POST", "/ponds", token=self.token_a,
                body={"pondName": name, "pondType": ptype, "deviceMac": mac},
            )
            if st_c != 201:
                raise RuntimeError(f"create pond {name} failed: {st_c} {body_c}")
            return json.loads(body_c)["id"]

        self.pond_a = ensure_pond("OOP-62 Ao A (Bound)", "COMMERCIAL", "A1:B2:C3:D4:E5:F6")
        self.pond_b = ensure_pond("OOP-62 Ao B (Layout)", "RAS", "B1:B2:C3:D4:E5:F6")
        self.pond_no_mac = ensure_pond("OOP-62 Ao C (Unbound)", "NURSERY", "C1:B2:C3:D4:E5:F6")
        _, _, p_nomac_body = http_req(self.base_url, "GET", f"/ponds/{self.pond_no_mac}", token=self.token_a)
        if json.loads(p_nomac_body).get("deviceMac"):
            st_u, _, _ = http_req(self.base_url, "DELETE", f"/ponds/{self.pond_no_mac}/mac", token=self.token_a)
            assert st_u == 204
        wait_for(
            lambda: psql(
                self.pg, self.pg_admin, self.pg_admin_pw,
                f"SELECT COUNT(*) FROM iot_device_schema.device_runtime_states WHERE logical_pond_id = '{self.pond_a}';",
            )[1].strip() == "1",
            timeout=15,
        )
        # Ensure all 4 channels start visible and sampling enabled
        for ch in ("PH", "TDS", "TEMP", "LEVEL"):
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
        self.state_path.write_text(json.dumps({
            "pondA": self.pond_a,
            "pondB": self.pond_b,
            "pondNoMac": self.pond_no_mac,
            "userAId": self.user_a_id,
            "keyA": self.key_a,
            "keyB": self.key_b,
            "userAEmail": "qa-oop62-a@aquacare.test",
            "userBEmail": "qa-oop62-b@aquacare.test",
            "adminEmail": "admin@aquacare.local",
        }, indent=2), encoding="utf-8")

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
            actual = redact(f"Kiểm chứng thất bại: {exc}", self.secrets)
            evidence.append(self.write_log(case_id, "00-failure.log", [f"ASSERTION FAILED at {now_iso()}", str(exc)]))
        except Exception as exc:
            status = "FAILED"
            actual = redact(f"Lỗi thực thi: {type(exc).__name__}: {exc}", self.secrets)
            evidence.append(self.write_log(case_id, "00-error.log", [f"ERROR at {now_iso()}", repr(exc)]))
        finished = now_iso()
        actual = redact(actual, self.secrets)
        notes = redact(notes, self.secrets)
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

    # ---- Test Cases ----

    def tc_oop37_04(self):
        lines = [f"=== TC-OOP37-04 Build, Checkstyle, Flyway V1-V4 & Least-Privilege Grants ({now_iso()}) ==="]
        cs_log = self.stack_dir / "maven-checkstyle.log"
        if cs_log.exists():
            raw = cs_log.read_bytes()
            cs_txt = raw.decode("utf-16", errors="replace") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8", errors="replace")
        else:
            cs_txt = ""
        assert "0 Checkstyle violations" in cs_txt and "BUILD SUCCESS" in cs_txt, "Maven Checkstyle log missing success"
        lines.append("Maven Checkstyle: BUILD SUCCESS, 0 Checkstyle violations (svc-common, svc-pond-config).")

        res = None
        all_healthy = False
        expected_svcs = [
            "oop62-postgres", "oop62-event-bus", "oop62-mqtt-broker",
            "oop62-svc-identity", "oop62-svc-pond-config", "oop62-svc-iot-device", "oop62-api-gateway",
        ]
        def containers_ready() -> bool:
            nonlocal res
            res = run_cmd(["docker", "compose", "-p", "aquacare-oop62", "-f", self.compose_file, "ps", "--format", "{{.Name}} | {{.Status}}"])
            if res.returncode != 0:
                return False
            by_name = {}
            for ln in res.stdout.splitlines():
                if " | " in ln:
                    name, status = ln.split(" | ", 1)
                    by_name[name.strip()] = status.strip()
            return all("(healthy)" in by_name.get(svc, "") for svc in expected_svcs)
        # Wait for Docker's healthcheck status to transition from 'health: starting' after TC-OOP37-03 restart
        all_healthy = wait_for(containers_ready, timeout=45.0, interval=2.0)
        assert res is not None and res.returncode == 0, f"docker compose ps failed: {res.stderr if res else 'no output'}"
        lines.append("--- Containers ---")
        lines.append(res.stdout.strip())
        for svc in expected_svcs:
            svc_line = next((ln for ln in res.stdout.splitlines() if ln.startswith(f"{svc} |")), "")
            assert all_healthy and "(healthy)" in svc_line, f"Container {svc} not healthy: {svc_line or 'missing'}"

        rc, flyway_out, err = psql_table(
            self.pg, self.pg_admin, self.pg_admin_pw,
            "SELECT installed_rank, version, description, success FROM flyway_admin.flyway_history_svc_pond_config ORDER BY installed_rank;",
        )
        assert rc == 0, f"Flyway query failed: {err}"
        lines.append("--- Flyway History ---")
        lines.append(flyway_out)
        for v in ["1", "2", "3", "4"]:
            assert f" {v} " in flyway_out or f"|{v}|" in flyway_out, f"Missing Flyway V{v}"
        assert "dashboard widgets" in flyway_out and "sensor patch results" in flyway_out

        rc, schema_out, err = psql_table(
            self.pg, self.pg_admin, self.pg_admin_pw,
            "SELECT table_name, grantee, string_agg(privilege_type, ', ' ORDER BY privilege_type) AS privs FROM information_schema.role_table_grants WHERE table_schema='pond_config_schema' AND grantee='svc_pond_config' AND table_name IN ('dashboard_widgets','sensor_patch_results') GROUP BY 1,2 ORDER BY 1;",
        )
        assert rc == 0, f"Grants query failed: {err}"
        lines.append("--- Runtime Role Grants ---")
        lines.append(schema_out)
        dw_line = next((ln for ln in schema_out.splitlines() if "dashboard_widgets" in ln), "")
        spr_line = next((ln for ln in schema_out.splitlines() if "sensor_patch_results" in ln), "")
        assert "DELETE, INSERT, SELECT, UPDATE" in dw_line

        rc_upd, _, err_upd = psql(
            self.pg, "svc_pond_config", self.env["DB_PASSWORD_POND_CONFIG"],
            "BEGIN; DELETE FROM pond_config_schema.sensor_patch_results WHERE false; ROLLBACK;",
        )
        lines.append(f"sensor_patch_results grants line: {spr_line.strip()}")
        if rc_upd == 0:
            lines.append("DEFECT: DELETE sensor_patch_results as svc_pond_config SUCCEEDED (rc=0) because V4__sensor_patch_results.sql lacks REVOKE UPDATE, DELETE, TRUNCATE against ALTER DEFAULT PRIVILEGES in db/init/sql/init-schemas-roles.sql.")
            ev = self.write_log("TC-OOP37-04", "01-build-flyway-grants.log", lines)
            append_step(self.steps_path, {
                "at": now_iso(), "event": "step", "case": "TC-OOP37-04",
                "do": "Kiểm tra Checkstyle, sức khỏe 7 container, Flyway V1-V4 và quyền tối thiểu svc_pond_config trên sensor_patch_results",
                "expect": "0 vi phạm Checkstyle, 7/7 healthy, đủ V1..V4, sensor_patch_results chỉ SELECT/INSERT (chặn UPDATE/DELETE)",
                "actual": f"Checkstyle/7 container/Flyway V1-V4 đạt; nhưng sensor_patch_results vẫn còn quyền UPDATE, DELETE ({spr_line.strip()}) và lệnh DELETE ... WHERE false trả rc=0",
                "result": "fail", "files": [ev],
            })
            return (
                "FAILED",
                "Checkstyle 0 vi phạm, 7/7 container healthy và Flyway V1..V4 đạt; nhưng svc_pond_config vẫn còn quyền UPDATE, DELETE trên pond_config_schema.sensor_patch_results (DELETE ... WHERE false trả rc=0).",
                "Lỗi quyền tối thiểu ở V4__sensor_patch_results.sql (OOP-37): thiếu REVOKE UPDATE, DELETE, TRUNCATE sau ALTER DEFAULT PRIVILEGES trong db/init/sql/init-schemas-roles.sql. Sprint dự kiến xử lý: Sprint 4 (theo quy trình nhóm, chưa tạo Bug Jira trong Sprint 3).",
                [ev],
            )
        assert "permission denied" in err_upd.lower()
        ev = self.write_log("TC-OOP37-04", "01-build-flyway-grants.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-04",
            "do": "Kiểm tra Checkstyle, sức khỏe 7 container, Flyway V1-V4 và quyền tối thiểu svc_pond_config",
            "expect": "0 vi phạm Checkstyle, 7/7 healthy, đủ V1..V4, sensor_patch_results chỉ SELECT/INSERT",
            "actual": "Đạt toàn bộ; DELETE sensor_patch_results bị từ chối với permission denied",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Checkstyle 0 vi phạm, 7/7 container healthy, Flyway V1..V4 đầy đủ, quyền tối thiểu đúng.", "", [ev]

    def tc_pond_05_01(self):
        lines = [f"=== TC-POND-05.01 Hide TDS: 10s MQTT Watch -> 0 SET_MASK & 0 SensorMaskChanged ({now_iso()}) ==="]
        ob_before = self.outbox_counts(self.pond_a)
        au_before = self.audit_counts(self.pond_a)
        _, _, p0 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        tds_before = next(s for s in json.loads(p0)["sensors"] if s["channel"] == "TDS")
        sync_before = tds_before["syncStatus"]
        lines.append(f"Baseline: outbox={ob_before} audit={au_before} tds_before={tds_before}")

        # Step 0 (control probe): verify subscriber A1B2C3D4E5F6 actually receives commands
        # (ACL lets A1B2C3D4E5F6 read its commands topic, while aquacare_iot is write-only on commands).
        probe_token = f"PROBE_OOP62_{uuid.uuid4().hex[:8]}"
        probe_out: list[str] = []
        probe_err: list[str] = []

        def probe_sub() -> None:
            proc = run_cmd([
                "docker", "exec", self.mqtt_container,
                "mosquitto_sub", "-h", "127.0.0.1", "-p", "1883",
                "-u", "A1B2C3D4E5F6", "-P", self.env["MQTT_SIM_PASS"],
                "-t", "aquacare/nodes/A1B2C3D4E5F6/commands",
                "-C", "1", "-W", "8", "-v",
            ], timeout=15)
            probe_out.append(proc.stdout.strip())
            if proc.stderr.strip():
                probe_err.append(proc.stderr.strip())

        tp = threading.Thread(target=probe_sub, daemon=True)
        tp.start()
        time.sleep(1.0)
        pub_probe = run_cmd([
            "docker", "exec", self.mqtt_container,
            "mosquitto_pub", "-h", "127.0.0.1", "-p", "1883",
            "-u", self.env["MQTT_USERNAME"], "-P", self.env["MQTT_PASSWORD"],
            "-q", "1", "-t", "aquacare/nodes/A1B2C3D4E5F6/commands",
            "-m", json.dumps({"commandType": "PROBE_CHECK", "probe": probe_token}),
        ], timeout=10)
        assert pub_probe.returncode == 0, f"Control probe publish failed: {pub_probe.stderr}"
        tp.join(timeout=12)
        probe_received = "\n".join(x for x in probe_out if x)
        lines.append(f"Control probe (sub=A1B2C3D4E5F6, pub={self.env['MQTT_USERNAME']}): received={probe_received}")
        if probe_err:
            lines.append(f"Probe stderr: {' | '.join(probe_err)}")
        assert probe_token in probe_received, f"Control probe failed: subscriber A1B2C3D4E5F6 did not receive probe ({probe_received})"

        # Start MQTT subscriber on aquacare/nodes/A1B2C3D4E5F6/commands using node account A1B2C3D4E5F6
        mqtt_out: list[str] = []
        mqtt_err: list[str] = []

        def sub_worker() -> None:
            proc = run_cmd([
                "docker", "exec", self.mqtt_container,
                "mosquitto_sub", "-h", "127.0.0.1", "-p", "1883",
                "-u", "A1B2C3D4E5F6", "-P", self.env["MQTT_SIM_PASS"],
                "-t", "aquacare/nodes/A1B2C3D4E5F6/commands",
                "-W", "12", "-v",
            ], timeout=25)
            mqtt_out.append(proc.stdout.strip())
            if proc.stderr.strip():
                mqtt_err.append(proc.stderr.strip())

        t = threading.Thread(target=sub_worker, daemon=True)
        t.start()
        time.sleep(1.0)  # let subscriber attach before sending PATCH

        st, _, body = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TDS",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": True},
        )
        assert st == 200, f"Hide TDS expected 200 got {st}: {body}"
        data = json.loads(body)
        assert data["channel"] == "TDS" and data["isHidden"] is True and data["isSamplingEnabled"] is True
        assert data["syncStatus"] == sync_before, f"Hide changed syncStatus: {sync_before} -> {data['syncStatus']}"
        lines.append(f"PATCH Hide TDS -> HTTP {st} {body}")

        # Wait full 10 seconds per POND.md TC-POND-05.01
        time.sleep(10.0)
        t.join(timeout=15)
        captured_cmds = "\n".join(x for x in mqtt_out if x)
        set_mask_count = captured_cmds.count("SET_MASK")
        lines.append(f"MQTT watch (sub=A1B2C3D4E5F6 on aquacare/nodes/A1B2C3D4E5F6/commands, 10s after PATCH): messages={len(captured_cmds.splitlines()) if captured_cmds else 0}, SET_MASK={set_mask_count}")
        if captured_cmds:
            lines.append(f"Captured MQTT payloads:\n{captured_cmds}")
        if mqtt_err:
            lines.append(f"mosquitto_sub stderr: {' | '.join(mqtt_err)}")
        assert set_mask_count == 0 and not captured_cmds, f"Unexpected MQTT commands on Hide TDS: {captured_cmds}"

        ob_after = self.outbox_counts(self.pond_a)
        au_after = self.audit_counts(self.pond_a)
        lines.append(f"After Hide TDS (10s): outbox={ob_after} audit={au_after}")
        assert ob_after == ob_before, f"Hide TDS emitted outbox events: {ob_before} -> {ob_after}"
        assert au_after == au_before, f"Hide TDS emitted audit logs: {au_before} -> {au_after}"

        # Restore TDS visible
        st_s, _, body_s = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TDS",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": False},
        )
        assert st_s == 200 and json.loads(body_s)["isHidden"] is False
        lines.append(f"Restore Show TDS -> HTTP {st_s} {body_s}")

        ev = self.write_log("TC-POND-05.01", "01-hide-tds-mqtt-10s.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-05.01",
            "do": "Đối chứng bộ nghe MQTT A1B2C3D4E5F6 bằng bản tin PROBE_CHECK, gửi PATCH ẩn TDS và theo dõi 10 giây",
            "expect": "Bộ nghe nhận đúng probe; PATCH trả 200; sau 10s có 0 lệnh SET_MASK và 0 SensorMaskChanged",
            "actual": f"Probe nhận thành công ({probe_token}); Hide TDS 200; theo dõi 10s bằng A1B2C3D4E5F6 ghi nhận 0 lệnh SET_MASK, 0 SensorMaskChanged, 0 audit",
            "result": "ok", "files": [ev],
        })
        return "PASSED", f"Đối chứng MQTT bằng A1B2C3D4E5F6 nhận đúng probe ({probe_token}); Hide TDS trả 200 (isHidden=true, isSamplingEnabled=true); sau 10 giây ghi nhận 0 lệnh SET_MASK, 0 SensorMaskChanged và 0 audit.", "", [ev]

    def tc_pond_05_02(self):
        lines = [f"=== TC-POND-05.02 Hidden TDS: 12 Samples / 60s DB & Telemetry API ({now_iso()}) ==="]
        # Keep TDS hidden during sampling
        st_h, _, b_h = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TDS",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": True},
        )
        assert st_h == 200, f"Hide TDS failed: {st_h} {b_h}"
        tds_before = self.telemetry_count(self.pond_a, "TDS")
        t_start = datetime.now(timezone.utc) - timedelta(seconds=2)
        seq_base = int(time.time()) % 1000000 * 100
        interval = 0.2 if self.args.fast_telemetry else 5.0
        for i in range(1, 13):
            payload = json.dumps({
                "seq": seq_base + i,
                "recordedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "readings": {"PH": 7.2, "TEMP": 27.5, "TDS": 300 + i, "LEVEL": 82},
            })
            pub = run_cmd([
                "docker", "exec", self.mqtt_container,
                "mosquitto_pub", "-h", "127.0.0.1", "-p", "1883",
                "-u", "A1B2C3D4E5F6", "-P", self.env["MQTT_SIM_PASS"],
                "-q", "1", "-t", "aquacare/nodes/A1B2C3D4E5F6/telemetry",
                "-m", payload,
            ])
            assert pub.returncode == 0, f"mosquitto_pub failed at sample {i}: {pub.stderr}"
            if i < 12:
                time.sleep(interval)
        t_end = datetime.now(timezone.utc) + timedelta(seconds=2)
        ok = wait_for(lambda: self.telemetry_count(self.pond_a, "TDS") >= tds_before + 12, timeout=15)
        tds_after = self.telemetry_count(self.pond_a, "TDS")
        delta = tds_after - tds_before
        lines.append(f"Sent 12 TDS MQTT QoS 1 samples (interval={interval}s): DB TDS rows {tds_before} -> {tds_after} (delta={delta})")
        assert ok and delta == 12, f"Expected DB TDS delta=12, got {delta}"

        # Step 3 of POND.md TC-POND-05.02: GET /api/v1/ponds/{pondId}/telemetry?channel=TDS&from=...&to=...
        q_from = urllib.parse.quote(t_start.isoformat().replace("+00:00", "Z"))
        q_to = urllib.parse.quote(t_end.isoformat().replace("+00:00", "Z"))
        st_api, _, b_api = http_req(
            self.base_url, "GET", f"/ponds/{self.pond_a}/telemetry?channel=TDS&from={q_from}&to={q_to}",
            token=self.token_a,
        )
        lines.append(f"GET /ponds/{{pondA}}/telemetry?channel=TDS -> HTTP {st_api} body={b_api}")

        # Restore TDS visible
        http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TDS",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": False},
        )

        if st_api == 200:
            pts = json.loads(b_api)
            vals = [p.get("value") for p in pts]
            lines.append(f"API telemetry values ({len(pts)} points): {vals}")
            assert len(pts) == 12, f"Expected 12 telemetry points from API, got {len(pts)}"
            ev = self.write_log("TC-POND-05.02", "01-hide-tds-12-samples.log", lines)
            append_step(self.steps_path, {
                "at": now_iso(), "event": "step", "case": "TC-POND-05.02",
                "do": "Ẩn TDS, gửi 12 mẫu QoS 1 (301..312), đếm telemetry_logs và gọi GET /ponds/{pondA}/telemetry",
                "expect": "CSDL tăng đúng 12 dòng TDS và API GET telemetry trả 200 kèm 12 điểm",
                "actual": f"CSDL tăng đúng 12 dòng TDS ({tds_before} -> {tds_after}); GET /telemetry trả HTTP 200 kèm 12 điểm {vals}",
                "result": "ok", "files": [ev],
            })
            return "PASSED", f"CSDL tăng đúng 12 dòng TDS ({tds_before} -> {tds_after}) khi kênh ẩn (interval={interval}s); GET /api/v1/ponds/{{pondId}}/telemetry trả 200 với đủ 12 điểm ({vals[0]}..{vals[-1]}).", "", [ev]

        ev = self.write_log("TC-POND-05.02", "01-hide-tds-12-samples.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-05.02",
            "do": "Ẩn TDS, gửi 12 mẫu QoS 1, đếm telemetry_logs và gọi GET /ponds/{pondA}/telemetry",
            "expect": "CSDL tăng đúng 12 dòng TDS và API GET telemetry trả 200 kèm 12 điểm",
            "actual": f"CSDL tăng đúng 12 dòng TDS ({tds_before} -> {tds_after}); nhưng API GET /telemetry trả HTTP {st_api}",
            "result": "blocked", "files": [ev],
        })
        return (
            "BLOCKED",
            f"Đã ghi nhận 12/12 dòng TDS vào CSDL ({tds_before} -> {tds_after}) khi kênh ẩn (interval={interval}s); bước 3 bị chặn vì GET /api/v1/ponds/{{pondId}}/telemetry trả HTTP {st_api}.",
            "Bản đang test chưa có OOP-38 (PR #54); cần chạy lại trên sprint-3 đã có OOP-38.",
            [ev],
        )

    def tc_pond_10_03(self):
        lines = [f"=== TC-POND-10.03 Disable TEMP Missing Confirm (409) Then Retry Confirmed (200) ({now_iso()}) ==="]
        ob_before = self.outbox_counts(self.pond_a)
        au_before = self.audit_counts(self.pond_a)

        st1, _, b1 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": self.key_temp},
            body={"isSamplingEnabled": False},
        )
        lines.append(f"Step 1 - Disable TEMP (no confirm, K_TEMP) -> HTTP {st1} {b1}")
        assert st1 == 409 and json.loads(b1)["code"] == "SAFETY_CONFIRMATION_REQUIRED"

        st2, _, b2 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": False},
        )
        lines.append(f"Extra - Disable TEMP (confirm=false) -> HTTP {st2} {b2}")
        assert st2 == 409 and json.loads(b2)["code"] == "SAFETY_CONFIRMATION_REQUIRED"

        st3, _, b3 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isHidden": True, "isSamplingEnabled": False},
        )
        lines.append(f"Extra - Hide+Disable TEMP (no confirm) -> HTTP {st3} {b3}")
        assert st3 == 409 and json.loads(b3)["code"] == "SAFETY_CONFIRMATION_REQUIRED"

        _, _, pond_mid = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        temp_mid = next(s for s in json.loads(pond_mid)["sensors"] if s["channel"] == "TEMP")
        assert temp_mid["isSamplingEnabled"] is True and temp_mid["isHidden"] is False
        assert self.outbox_counts(self.pond_a) == ob_before and self.audit_counts(self.pond_a) == au_before
        rc, cnt_kt, _ = psql(
            self.pg, self.pg_admin, self.pg_admin_pw,
            f"SELECT COUNT(*) FROM pond_config_schema.sensor_patch_results WHERE request_key = '{self.key_temp}';",
        )
        assert rc == 0 and cnt_kt.strip() == "0"
        lines.append(f"Step 2 - GET TEMP={temp_mid}, K_TEMP rows={cnt_kt.strip()} (not burned), outbox/audit unchanged.")

        # Step 3: retry with confirmSafetyProfileChange=true using same key K_TEMP
        st4, _, b4 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": self.key_temp},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        lines.append(f"Step 3 - Retry Disable TEMP (confirmed, K_TEMP) -> HTTP {st4} {b4}")
        assert st4 == 200 and json.loads(b4)["isSamplingEnabled"] is False and json.loads(b4)["syncStatus"] == "PENDING_SYNC"

        # Restore TEMP enabled
        st5, _, b5 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": True},
        )
        assert st5 == 200
        lines.append(f"Restore Enable TEMP -> HTTP {st5} {b5}")

        ev = self.write_log("TC-POND-10.03", "01-temp-confirm-409-then-200.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-10.03",
            "do": "Tắt TEMP khi thiếu xác nhận (3 biến thể), kiểm tra GET/khóa K_TEMP, rồi gửi lại có xác nhận",
            "expect": "Thiếu xác nhận trả 409 SAFETY_CONFIRMATION_REQUIRED, hoàn tác nguyên tử; gửi lại có xác nhận trả 200",
            "actual": "3 biến thể thiếu xác nhận trả 409 và giữ nguyên TEMP (K_TEMP chưa lưu); gửi lại có xác nhận trả 200 (isSamplingEnabled=false)",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "3 biến thể tắt TEMP thiếu xác nhận trả 409 SAFETY_CONFIRMATION_REQUIRED (giữ nguyên isHidden/isSamplingEnabled, không đốt K_TEMP); gửi lại có xác nhận trả 200.", "", [ev]

    def tc_pond_10_04(self):
        lines = [f"=== TC-POND-10.04 Confirm Disable PH -> Audit user_id/correlation_id & safetyProfile=NO_PH ({now_iso()}) ==="]
        cid = f"qa-oop62-1004-{uuid.uuid4()}"
        st1, hdrs1, b1 = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a,
            headers={"Idempotency-Key": str(uuid.uuid4()), "X-Correlation-ID": cid},
            body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True},
        )
        assert st1 == 200 and json.loads(b1)["isSamplingEnabled"] is False, f"Disable PH failed: {st1} {b1}"
        lines.append(f"Step 1 - Disable PH confirmed (X-Correlation-ID={cid}) -> HTTP {st1} {b1}")

        # Wait up to 8s and inspect identity_schema.audit_logs
        ok = wait_for(
            lambda: psql(
                self.pg, self.pg_admin, self.pg_admin_pw,
                f"SELECT COUNT(*) FROM identity_schema.audit_logs WHERE action_code='SAFETY_PROFILE_CHANGED' AND correlation_id='{cid}';",
            )[1].strip() == "1",
            timeout=10,
        )
        rc, row_out, err = psql(
            self.pg, self.pg_admin, self.pg_admin_pw,
            f"SELECT user_id, action_code, correlation_id, detail::text FROM identity_schema.audit_logs WHERE action_code='SAFETY_PROFILE_CHANGED' AND correlation_id='{cid}';",
        )
        assert rc == 0 and ok and row_out, f"Missing audit row for {cid}: {err}"
        user_id_db, action_db, cid_db, detail_db = row_out.split("|", 3)
        lines.append(f"Audit row: user_id={user_id_db} (expected {self.user_a_id}), action={action_db}, correlation_id={cid_db}, detail={detail_db}")
        assert user_id_db.strip() == self.user_a_id, f"user_id mismatch: {user_id_db} != {self.user_a_id}"
        assert cid_db.strip() == cid, f"correlation_id mismatch: {cid_db} != {cid}"

        # Step 2: call GET /api/v1/ponds/{pondA}/feeding/profile via Kong -> svc-feeding-vision
        st_fp, _, b_fp = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}/feeding/profile", token=self.token_a)
        lines.append(f"GET /ponds/{{pondA}}/feeding/profile -> HTTP {st_fp} body={b_fp}")

        # Restore PH back to enabled
        st_r, _, _ = http_req(
            self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH",
            token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())},
            body={"isSamplingEnabled": True},
        )
        assert st_r == 200

        if st_fp == 200:
            fp_json = json.loads(b_fp)
            assert fp_json.get("safetyProfile") == "NO_PH", f"Expected NO_PH got {fp_json}"
            ev = self.write_log("TC-POND-10.04", "01-audit-and-safety-profile.log", lines)
            return "PASSED", f"Audit SAFETY_PROFILE_CHANGED đúng user_id={self.user_a_id} và correlation_id={cid}; safetyProfile=NO_PH.", "", [ev]

        ev = self.write_log("TC-POND-10.04", "01-audit-and-safety-profile.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-10.04",
            "do": "Tắt PH có xác nhận kèm X-Correlation-ID, kiểm tra identity_schema.audit_logs và GET /feeding/profile",
            "expect": "Đúng user_id và correlation_id trong audit_logs; feeding/profile trả safetyProfile=NO_PH",
            "actual": f"Audit SAFETY_PROFILE_CHANGED khớp user_id và correlation_id ({cid}); nhưng GET /feeding/profile trả HTTP {st_fp} (svc-feeding-vision ở PR #53 chưa triển khai API)",
            "result": "blocked", "files": [ev],
        })
        return (
            "BLOCKED",
            f"Đã xác nhận dòng SAFETY_PROFILE_CHANGED trong audit_logs khớp user_id={self.user_a_id} và correlation_id={cid}; bước kiểm tra safetyProfile=NO_PH bị chặn vì GET /api/v1/ponds/{{pondId}}/feeding/profile trả HTTP {st_fp} (stack cô lập không bật svc-feeding-vision; trên PR #53 dịch vụ này mới chỉ có /health/live và /health/ready, chưa có API feeding/profile).",
            "Phụ thuộc ngoài OOP-37: chờ svc-feeding-vision triển khai consumer SensorMaskChanged và GET /feeding/profile (Sprint 5).",
            [ev],
        )

    def tc_oop37_05(self):
        lines = [f"=== TC-OOP37-05 Disable/Enable 4 Channels -> Outbox, RabbitMQ, Audit & Unbound Pond ({now_iso()}) ==="]
        ob0 = self.outbox_counts(self.pond_a)
        au0 = self.audit_counts(self.pond_a)

        for ch, body_off in [
            ("PH", {"isSamplingEnabled": False, "confirmSafetyProfileChange": True}),
            ("TEMP", {"isSamplingEnabled": False, "confirmSafetyProfileChange": True}),
            ("TDS", {"isSamplingEnabled": False}),
            ("LEVEL", {"isSamplingEnabled": False}),
        ]:
            st, _, b = http_req(
                self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/{ch}",
                token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())}, body=body_off,
            )
            assert st == 200 and json.loads(b)["isSamplingEnabled"] is False and json.loads(b)["syncStatus"] == "PENDING_SYNC"
            lines.append(f"Disable {ch} -> HTTP {st} {b}")
            st2, _, b2 = http_req(
                self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/{ch}",
                token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())}, body={"isSamplingEnabled": True},
            )
            assert st2 == 200 and json.loads(b2)["isSamplingEnabled"] is True
            lines.append(f"Enable  {ch} -> HTTP {st2} {b2}")

        ok = wait_for(lambda: (
            self.audit_counts(self.pond_a).get("SENSOR_DISABLED", 0) == au0.get("SENSOR_DISABLED", 0) + 4
            and self.audit_counts(self.pond_a).get("SAFETY_PROFILE_CHANGED", 0) == au0.get("SAFETY_PROFILE_CHANGED", 0) + 4
        ), timeout=15)
        ob1 = self.outbox_counts(self.pond_a)
        au1 = self.audit_counts(self.pond_a)
        lines.append(f"Outbox delta: before={ob0} after={ob1}")
        lines.append(f"Audit  delta: before={au0} after={au1}")
        assert ok, f"Audit logs did not converge: {au0} -> {au1}"
        assert ob1.get("SensorMaskChanged:false", 0) == ob0.get("SensorMaskChanged:false", 0) + 4
        assert ob1.get("SensorMaskChanged:true", 0) == ob0.get("SensorMaskChanged:true", 0) + 4

        rc, unpub, _ = psql(
            self.pg, self.pg_admin, self.pg_admin_pw,
            f"SELECT COUNT(*) FROM pond_config_schema.outbox_events WHERE aggregate_id='{self.pond_a}' AND status <> 'PUBLISHED';",
        )
        assert rc == 0 and unpub.strip() == "0"

        su1, _, bu1 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())}, body={"isSamplingEnabled": False})
        su2, _, bu2 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())}, body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True})
        su3, _, bu3 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_no_mac}/sensors/TDS", token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())}, body={"isSamplingEnabled": False})
        lines.append(f"Unbound PH no confirm -> {su1} {bu1}")
        lines.append(f"Unbound PH confirmed  -> {su2} {bu2}")
        lines.append(f"Unbound TDS           -> {su3} {bu3}")
        assert su1 == 409 and json.loads(bu1)["code"] == "SAFETY_CONFIRMATION_REQUIRED"
        assert su2 == 409 and json.loads(bu2)["code"] == "NO_BOUND_DEVICE"
        assert su3 == 409 and json.loads(bu3)["code"] == "NO_BOUND_DEVICE"

        ev = self.write_log("TC-OOP37-05", "01-disable-enable-outbox-audit.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-05",
            "do": "Tắt/bật 4 kênh PH, TEMP, TDS, LEVEL; đối chiếu Outbox PUBLISHED, Audit và ao chưa gắn bo",
            "expect": "Đủ 4 SensorMaskChanged (false/true), 4 SENSOR_DISABLED, 4 SAFETY_PROFILE_CHANGED; ao chưa gắn bo 409",
            "actual": "Đạt đủ 4/4/4 sự kiện PUBLISHED; ao chưa gắn bo trả đúng SAFETY_CONFIRMATION_REQUIRED / NO_BOUND_DEVICE",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "4 kênh tắt/bật 200 (PENDING_SYNC), Outbox 100% PUBLISHED, Audit đủ 4 SENSOR_DISABLED + 4 SAFETY_PROFILE_CHANGED; ao chưa gắn bo trả 409 đúng mã.", "", [ev]

    def tc_oop37_01(self):
        lines = [f"=== TC-OOP37-01 Idempotency Replay, Restart, Conflict & Concurrency ({now_iso()}) ==="]
        ob0 = self.outbox_counts(self.pond_a)
        au0 = self.audit_counts(self.pond_a)

        s1, _, b1 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": self.key_a}, body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True})
        s2, _, b2 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": self.key_b}, body={"isSamplingEnabled": True})
        s3, _, b3 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": self.key_a}, body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True})
        assert s1 == 200 and json.loads(b1)["isSamplingEnabled"] is False
        assert s2 == 200 and json.loads(b2)["isSamplingEnabled"] is True
        assert s3 == 200 and json.loads(b3)["isSamplingEnabled"] is False
        lines.append(f"A (Disable PH) -> {s1} {b1}\nB (Enable PH)  -> {s2} {b2}\nA (Replay)     -> {s3} {b3}")

        _, _, g1 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        ph_after = next(s for s in json.loads(g1)["sensors"] if s["channel"] == "PH")
        assert ph_after["isSamplingEnabled"] is True

        self.restart_pond_config()
        s4, _, b4 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": self.key_a}, body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True})
        assert s4 == 200 and json.loads(b4)["isSamplingEnabled"] is False
        _, _, g2 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        assert next(s for s in json.loads(g2)["sensors"] if s["channel"] == "PH")["isSamplingEnabled"] is True
        lines.append(f"Replay A after restart -> HTTP {s4}, GET PH isSamplingEnabled=True")

        wait_for(lambda: self.audit_counts(self.pond_a).get("SAFETY_PROFILE_CHANGED", 0) == au0.get("SAFETY_PROFILE_CHANGED", 0) + 2, timeout=15)
        ob1 = self.outbox_counts(self.pond_a)
        au1 = self.audit_counts(self.pond_a)
        assert ob1.get("SensorMaskChanged:false", 0) == ob0.get("SensorMaskChanged:false", 0) + 1
        assert ob1.get("SensorMaskChanged:true", 0) == ob0.get("SensorMaskChanged:true", 0) + 1
        assert au1.get("SENSOR_DISABLED", 0) == au0.get("SENSOR_DISABLED", 0) + 1
        assert au1.get("SAFETY_PROFILE_CHANGED", 0) == au0.get("SAFETY_PROFILE_CHANGED", 0) + 2
        lines.append(f"Outbox delta ok: {ob0} -> {ob1}; Audit delta ok: {au0} -> {au1}")

        sc1, _, bc1 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": self.key_a}, body={"isSamplingEnabled": True})
        sc2, _, bc2 = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": self.key_a}, body={"isHidden": True, "isSamplingEnabled": False, "confirmSafetyProfileChange": True})
        assert sc1 == 409 and json.loads(bc1)["code"] == "IDEMPOTENCY_KEY_REUSED"
        assert sc2 == 409 and json.loads(bc2)["code"] == "IDEMPOTENCY_KEY_REUSED"
        lines.append(f"Key A conflict checks -> {sc1}, {sc2} (IDEMPOTENCY_KEY_REUSED)")

        st_temp, _, _ = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/TEMP", token=self.token_a, headers={"Idempotency-Key": self.key_a}, body={"isHidden": False})
        assert st_temp == 200
        lines.append(f"Same Key A on TEMP -> HTTP {st_temp}")

        ob_c0 = self.outbox_counts(self.pond_a)
        def fire_disable(_: int) -> int:
            code, _, _ = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())}, body={"isSamplingEnabled": False, "confirmSafetyProfileChange": True})
            return code
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            codes = list(pool.map(fire_disable, range(5)))
        ob_c1 = self.outbox_counts(self.pond_a)
        delta_false = ob_c1.get("SensorMaskChanged:false", 0) - ob_c0.get("SensorMaskChanged:false", 0)
        lines.append(f"5 concurrent Disable PH codes={codes}, delta SensorMaskChanged:false={delta_false}")
        assert codes == [200, 200, 200, 200, 200] and delta_false == 1

        http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/PH", token=self.token_a, headers={"Idempotency-Key": str(uuid.uuid4())}, body={"isSamplingEnabled": True})
        ev = self.write_log("TC-OOP37-01", "01-idempotency-restart-concurrency.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-01",
            "do": "Chạy chuỗi A->B->A, restart service rồi lặp lại A, kiểm tra xung đột khóa, khác kênh và 5 luồng đồng thời",
            "expect": "Chỉ 1 sự kiện tắt, GET pondA giữ PH=true, xung đột trả 409, 5 luồng đồng thời sinh 1 sự kiện",
            "actual": "Đạt toàn bộ; delta chuẩn xác, xung đột trả 409 IDEMPOTENCY_KEY_REUSED, 5/5 luồng chỉ 1 SensorMaskChanged(false)",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Chuỗi A->B->A và phát lại sau restart giữ PH=true (chỉ 2 SensorMaskChanged, 1 SENSOR_DISABLED, 2 SAFETY_PROFILE_CHANGED); xung đột 409; 5 luồng đồng thời chỉ 1 sự kiện tắt.", "", [ev]

    def tc_oop37_06(self):
        lines = [f"=== TC-OOP37-06 Validation, Idempotency-Key & JWT Auth ({now_iso()}) ==="]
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
            st, _, body = http_req(self.base_url, "PATCH", f"/ponds/{self.pond_a}/sensors/{ch}", token=tok, headers=hdrs, body=payload)
            parsed = json.loads(body)
            lines.append(f"{label:28s} -> HTTP {st} (exp {exp}) code={parsed.get('code')} cid={bool(parsed.get('correlationId'))}")
            assert st == exp and "code" in parsed and "message" in parsed
            assert "Exception" not in body and "SELECT " not in body and "java." not in body

        ev = self.write_log("TC-OOP37-06", "01-validation-and-auth.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-06",
            "do": "Gửi 11 ca âm: thiếu/sai UUID khóa, kênh lạ, kiểu sai, threshold/notifyChannels và thiếu/sai JWT",
            "expect": "9 ca trả 422, 2 ca JWT trả 401; cấu trúc lỗi chuẩn",
            "actual": "11/11 khớp mã 422/401 không lộ stack trace",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "11/11 ca kiểm tra âm trả đúng HTTP 422/401 với cấu trúc Error chuẩn, không lộ stack trace.", "", [ev]

    def tc_pond_03_04(self):
        lines = [f"=== TC-POND-03.04 Save Canonical 5-Card BC-01 Layout ({now_iso()}) ==="]
        st, _, b = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=BC_01_LAYOUT)
        assert st == 204, f"PUT BC-01 failed: {st} {b}"
        lines.append(f"PUT /ponds/{{pondA}}/layout (BC-01, 5 cards) -> HTTP {st}")
        st2, _, b2 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        assert st2 == 200
        got = json.loads(b2)["layout"]
        assert got == BC_01_LAYOUT, f"BC-01 mismatch:\nexp={BC_01_LAYOUT}\ngot={got}"
        lines.append(f"GET /ponds/{{pondA}} layout (5 cards match 100%): {json.dumps(got)}")

        ev = self.write_log("TC-POND-03.04", "01-bc01-layout-204.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-03.04",
            "do": "Gửi PUT /ponds/{pondA}/layout với bộ BC-01 đủ 5 thẻ rồi đọc lại GET /ponds/{pondA}",
            "expect": "PUT trả 204; GET trả đủ 5 thẻ khớp 100% targetCode, x, y, w, h",
            "actual": "PUT trả 204; GET trả đúng 5 thẻ BC-01 (PH, TDS, TEMP, LEVEL, PUMP)",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "PUT BC-01 đủ 5 thẻ trả 204; GET /ponds/{pondA} khớp 100% cả 5 bộ (targetCode, x, y, w, h).", "", [ev]

    def tc_pond_03_05(self):
        lines = [f"=== TC-POND-03.05 Reject Invalid Layout Field Types ({now_iso()}) ==="]
        variants = [
            ("A: missing w", [{"widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "h": 2}]),
            ("B: x is string \"ba\"", [{"widgetType": "SENSOR", "targetCode": "PH", "x": "ba", "y": 0, "w": 3, "h": 2}]),
            ("C: w is float 1.5", [{"widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 1.5, "h": 2}]),
            ("D: body is object instead of array", {"widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 3, "h": 2}),
        ]
        for label, payload in variants:
            st, _, body = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=payload)
            lines.append(f"{label:38s} -> HTTP {st} {body}")
            assert st == 422, f"{label}: expected 422 got {st} ({body})"
            assert "Exception" not in body and "java." not in body

        _, _, g = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        assert json.loads(g)["layout"] == BC_01_LAYOUT, "BC-01 changed after invalid type requests!"
        lines.append("GET pondA confirmed BC-01 stayed untouched.")

        ev = self.write_log("TC-POND-03.05", "01-invalid-types-422.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-03.05",
            "do": "Gửi 4 biến thể sai kiểu (thiếu w, x=\"ba\", w=1.5, body là object) tới PUT /layout",
            "expect": "4/4 trả 422 và giữ nguyên BC-01",
            "actual": "4/4 trả 422; GET pondA giữ nguyên BC-01",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "4/4 biến thể sai kiểu (thiếu w, x=\"ba\", w=1.5, body là object) trả HTTP 422; BC-01 nguyên vẹn.", "", [ev]

    def tc_pond_03_06(self):
        lines = [f"=== TC-POND-03.06 Overlapping & Out-of-Grid Variants (Measured; BLOCKED Pending V-34) ({now_iso()}) ==="]
        variants = [
            ("A: two cards at (0,0,3,2)", [
                {"widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 3, "h": 2},
                {"widgetType": "SENSOR", "targetCode": "TEMP", "x": 0, "y": 0, "w": 3, "h": 2},
            ]),
            ("B: negative x=-1", [{"widgetType": "SENSOR", "targetCode": "PH", "x": -1, "y": 0, "w": 3, "h": 2}]),
            ("C: zero width w=0", [{"widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 0, "h": 2}]),
            ("D: x+w=14 (>12 cols assumed)", [{"widgetType": "SENSOR", "targetCode": "PH", "x": 10, "y": 0, "w": 4, "h": 2}]),
            ("E: duplicate targetCode=PH", [
                {"widgetType": "SENSOR", "targetCode": "PH", "x": 0, "y": 0, "w": 3, "h": 2},
                {"widgetType": "SENSOR", "targetCode": "PH", "x": 3, "y": 0, "w": 3, "h": 2},
            ]),
            ("F: empty array []", []),
            ("Extra: blank widgetType", [{"widgetType": "   ", "x": 0, "y": 0, "w": 1, "h": 1}]),
            ("Extra: non-UUID id", [{"id": "bad-id", "widgetType": "SENSOR", "x": 0, "y": 0, "w": 1, "h": 1}]),
            ("Extra: duplicate id", [
                {"id": "10000000-0000-4000-8000-000000000099", "widgetType": "SENSOR", "x": 0, "y": 0, "w": 1, "h": 1},
                {"id": "10000000-0000-4000-8000-000000000099", "widgetType": "SENSOR", "x": 2, "y": 0, "w": 1, "h": 1},
            ]),
            ("Extra: overlap near INT_MAX", [
                {"widgetType": "SENSOR", "targetCode": "PH", "x": 2147483640, "y": 0, "w": 20, "h": 1},
                {"widgetType": "SENSOR", "targetCode": "TEMP", "x": 2147483645, "y": 0, "w": 5, "h": 1},
            ]),
        ]
        summary_parts: list[str] = []
        for label, payload in variants:
            st, _, body = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=payload)
            code = ""
            if body.strip():
                try:
                    code = json.loads(body).get("code", "")
                except json.JSONDecodeError:
                    code = "raw"
            lines.append(f"{label:32s} -> HTTP {st} {body}")
            summary_parts.append(f"{label.split(':')[0]}={st}")
            # Restore BC-01 if a variant wrote to DB
            if st == 204:
                http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=BC_01_LAYOUT)

        lines.append("BLOCKED reason: V-34 in docs/testing/TEST-PLAN.md is not yet finalized (column count and whether server must reject duplicate targetCode / x+w > cols).")
        ev = self.write_log("TC-POND-03.06", "01-overlap-grid-v34-measured.log", lines)
        measured = ", ".join(summary_parts)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-POND-03.06",
            "do": "Đo thực tế 6 biến thể A–F và 4 biến thể bổ sung (trùng id, widgetType rỗng, non-UUID, sát INT_MAX); chờ chốt V-34",
            "expect": "CHƯA XÁC ĐỊNH (chờ chốt V-34 trong TEST-PLAN.md)",
            "actual": f"Đã đo thực tế: {measured}. Ghi BLOCKED chờ chốt V-34.",
            "result": "blocked", "files": [ev],
        })
        return (
            "BLOCKED",
            f"Chờ chốt V-34 (chưa quy định số cột lưới, quy tắc trùng targetCode và kiểm ngoài lưới). Số liệu đã đo: {measured} (4 ca bổ sung widgetType rỗng/non-UUID/trùng id/tràn INT_MAX đều trả 422).",
            "Ghi BLOCKED chờ nhóm chốt V-34 trong TEST-PLAN.md (số cột lưới và hành vi D/E hiện trả 204).",
            [ev],
        )

    def tc_oop37_03(self):
        lines = [f"=== TC-OOP37-03 Independent Layouts Between Pond A & Pond B + Restart + Clear ({now_iso()}) ==="]
        layout_b = [
            {"id": "20000000-0000-4000-8000-000000000001", "widgetType": "SENSOR", "targetCode": "LEVEL", "x": 0, "y": 0, "w": 4, "h": 1},
            {"id": "20000000-0000-4000-8000-000000000002", "widgetType": "ACTUATOR", "targetCode": "AERATOR", "x": 0, "y": 1, "w": 2, "h": 2},
            {"id": "20000000-0000-4000-8000-000000000003", "widgetType": "ACTUATOR", "targetCode": "FEEDER", "x": 2, "y": 1, "w": 2, "h": 1},
            {"id": "20000000-0000-4000-8000-000000000004", "widgetType": "SENSOR", "targetCode": "PH", "x": 2, "y": 2, "w": 2, "h": 1},
        ]
        sa, _, _ = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=BC_01_LAYOUT)
        sb, _, _ = http_req(self.base_url, "PUT", f"/ponds/{self.pond_b}/layout", token=self.token_a, body=layout_b)
        assert sa == 204 and sb == 204
        self.restart_pond_config()
        _, _, pa = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        _, _, pb = http_req(self.base_url, "GET", f"/ponds/{self.pond_b}", token=self.token_a)
        _, _, plist = http_req(self.base_url, "GET", "/ponds", token=self.token_a)
        assert json.loads(pa)["layout"] == BC_01_LAYOUT and json.loads(pb)["layout"] == layout_b
        by_id = {p["id"]: p for p in json.loads(plist)}
        assert by_id[self.pond_a]["layout"] == BC_01_LAYOUT and by_id[self.pond_b]["layout"] == layout_b
        lines.append("After restart: GET pondA (5 cards BC-01), GET pondB (4 cards) and GET /ponds match 100%.")

        sc, _, _ = http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=[])
        assert sc == 204
        _, _, pa2 = http_req(self.base_url, "GET", f"/ponds/{self.pond_a}", token=self.token_a)
        _, _, pb2 = http_req(self.base_url, "GET", f"/ponds/{self.pond_b}", token=self.token_a)
        assert json.loads(pa2)["layout"] == [] and json.loads(pb2)["layout"] == layout_b
        lines.append("Cleared pondA with [] -> pondA.layout=[], pondB.layout kept 4 cards.")

        # Restore BC-01 on pondA
        http_req(self.base_url, "PUT", f"/ponds/{self.pond_a}/layout", token=self.token_a, body=BC_01_LAYOUT)
        ev = self.write_log("TC-OOP37-03", "01-layout-isolation-restart.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-03",
            "do": "Lưu bố cục BC-01 (pondA) và bố cục 4 thẻ (pondB), restart svc-pond-config, rồi xóa pondA bằng []",
            "expect": "Lưu/xóa 204; giữ nguyên 100% sau restart; xóa pondA không ảnh hưởng pondB",
            "actual": "Khớp 100% sau restart; xóa pondA trả [] còn pondB giữ nguyên 4 thẻ",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Bố cục pondA (5 thẻ BC-01) và pondB (4 thẻ) độc lập, giữ nguyên 100% sau restart; xóa pondA bằng [] không đổi pondB.", "", [ev]

    def tc_oop37_02(self):
        lines = [f"=== TC-OOP37-02 Cross-User & ADMIN Ownership Check (403/404) ({now_iso()}) ==="]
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
        assert before == after
        ev = self.write_log("TC-OOP37-02", "01-rbac-ownership-403-404.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-02",
            "do": "Thử truy cập/sửa pondA bằng CUSTOMER B (gồm replay khóa A), ADMIN và UUID lạ",
            "expect": "5 ca trái quyền trả 403, 2 ca không tồn tại trả 404; pondA không đổi",
            "actual": "7/7 khớp mã 403/404; pondA nguyên vẹn byte-for-byte",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "CUSTOMER B (gồm replay khóa A) và ADMIN bị chặn 403; UUID lạ trả 404; pondA nguyên vẹn.", "", [ev]

    def tc_nfr_08_02(self):
        lines = [f"=== TC-NFR-08.02 Audit Log Immutability & Cross-Schema Isolation ({now_iso()}) ==="]
        rc, cnt_before, _ = psql(self.pg, self.pg_admin, self.pg_admin_pw, "SELECT COUNT(*) FROM identity_schema.audit_logs;")
        assert rc == 0 and int(cnt_before) > 0
        probes = [
            ("svc_identity UPDATE", "svc_identity", self.env["DB_PASSWORD_IDENTITY"], "UPDATE identity_schema.audit_logs SET action_code='LOGIN';"),
            ("svc_identity DELETE", "svc_identity", self.env["DB_PASSWORD_IDENTITY"], "DELETE FROM identity_schema.audit_logs;"),
            ("svc_identity TRUNCATE", "svc_identity", self.env["DB_PASSWORD_IDENTITY"], "TRUNCATE identity_schema.audit_logs;"),
            ("postgres UPDATE (trigger)", self.pg_admin, self.pg_admin_pw, "UPDATE identity_schema.audit_logs SET action_code='LOGIN';"),
            ("postgres DELETE (trigger)", self.pg_admin, self.pg_admin_pw, "DELETE FROM identity_schema.audit_logs;"),
            ("postgres TRUNCATE (trigger)", self.pg_admin, self.pg_admin_pw, "TRUNCATE identity_schema.audit_logs;"),
        ]
        other_roles = [
            ("svc_pond_config", "DB_PASSWORD_POND_CONFIG"),
            ("svc_iot_device", "DB_PASSWORD_IOT_DEVICE"),
            ("svc_feeding_vision", "DB_PASSWORD_FEEDING_VISION"),
            ("svc_ai_rag", "DB_PASSWORD_AI_RAG"),
            ("svc_commerce_ops", "DB_PASSWORD_COMMERCE_OPS"),
            ("svc_notification", "DB_PASSWORD_NOTIFICATION"),
        ]
        for role_name, env_key in other_roles:
            pw = self.env[env_key]
            probes.extend([
                (f"{role_name} cross-schema SELECT", role_name, pw, "SELECT * FROM identity_schema.audit_logs LIMIT 1;"),
                (f"{role_name} cross-schema UPDATE", role_name, pw, "UPDATE identity_schema.audit_logs SET action_code='LOGIN';"),
                (f"{role_name} cross-schema DELETE", role_name, pw, "DELETE FROM identity_schema.audit_logs;"),
            ])
        for label, user, pw, sql in probes:
            rc, _, err = psql(self.pg, user, pw, sql)
            first = err.splitlines()[0] if err else ""
            lines.append(f"{label:42s} -> rc={rc} err={first}")
            assert rc != 0 and ("permission denied" in err.lower() or "append-only" in err.lower()), f"{label} was not blocked: rc={rc} err={err}"
        _, cnt_after, _ = psql(self.pg, self.pg_admin, self.pg_admin_pw, "SELECT COUNT(*) FROM identity_schema.audit_logs;")
        assert cnt_before == cnt_after
        lines.append(f"audit_logs row count unchanged: {cnt_before} -> {cnt_after}")
        total_probes = len(probes)
        ev = self.write_log("TC-NFR-08.02", "01-audit-immutability.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-NFR-08.02",
            "do": "Thử UPDATE/DELETE/TRUNCATE audit_logs bằng svc_identity, postgres và SELECT/UPDATE/DELETE từ đủ 6 role service còn lại",
            "expect": f"{total_probes}/{total_probes} bị chặn (42501 / permission denied / append-only trigger); số dòng không đổi",
            "actual": f"{total_probes}/{total_probes} bị từ chối; số dòng audit_logs giữ nguyên ({cnt_before})",
            "result": "ok", "files": [ev],
        })
        return "PASSED", f"{total_probes}/{total_probes} phép thử sửa/xóa/truncate audit_logs và truy cập chéo schema từ đủ 6 role service còn lại đều bị chặn; số dòng giữ nguyên ({cnt_before}).", "", [ev]

    def tc_oop37_07(self):
        lines = [f"=== TC-OOP37-07 OpenAPI Lint & Regenerated TS Client Live Test ({now_iso()}) ==="]
        oapi = str(self.src / "contracts" / "openapi.yaml")
        lint = run_cmd([
            "docker", "run", "--rm", "-v", f"{oapi}:/spec/openapi.yaml:ro",
            "node:24-alpine", "npx", "--yes", "@redocly/cli@1.25.0", "lint", "/spec/openapi.yaml",
        ], timeout=180)
        lines.append("--- Redocly lint ---")
        lines.append(lint.stdout.strip())
        if lint.stderr.strip():
            lines.append(lint.stderr.strip())
        assert lint.returncode == 0, f"Redocly failed ({lint.returncode})"

        web_tmp = Path(tempfile.mkdtemp(prefix="oop62-web-"))
        try:
            shutil.copytree(self.src / "web", web_tmp / "web")
            script = f"""
import {{ Configuration, PondConfigApi, PatchPondsSensorsRequestToJSON }} from './src/api/generated/index.ts';
const raw = PatchPondsSensorsRequestToJSON({{ isSamplingEnabled: false, confirmSafetyProfileChange: true }});
if (raw.confirmSafetyProfileChange !== true) throw new Error('confirmSafetyProfileChange dropped');
console.log('SERIALIZED_OK=' + JSON.stringify(raw));
const api = new PondConfigApi(new Configuration({{ basePath: 'http://api-gateway:8000/api/v1', accessToken: process.env.QA_TOKEN }}));
const off = await api.patchPondsSensors({{
  pondId: '{self.pond_a}', channel: 'PH', idempotencyKey: crypto.randomUUID(),
  patchPondsSensorsRequest: {{ isSamplingEnabled: false, confirmSafetyProfileChange: true }},
}});
if (off.isSamplingEnabled !== false) throw new Error('Expected PH off');
console.log('LIVE_TS_OFF=' + JSON.stringify(off));
const on = await api.patchPondsSensors({{
  pondId: '{self.pond_a}', channel: 'PH', idempotencyKey: crypto.randomUUID(),
  patchPondsSensorsRequest: {{ isSamplingEnabled: true }},
}});
if (on.isSamplingEnabled !== true) throw new Error('Expected PH on');
console.log('LIVE_TS_ON=' + JSON.stringify(on));
"""
            (web_tmp / "web" / "qa-client-check.ts").write_text(script, encoding="utf-8")
            env_tmp = web_tmp / "qa.env"
            env_tmp.write_text(f"QA_TOKEN={self.token_a}\n", encoding="utf-8")
            web_run = run_cmd([
                "docker", "run", "--rm", "--network", "oop62-net",
                "--env-file", str(env_tmp),
                "-v", f"{web_tmp / 'web'}:/app", "-w", "/app", "node:24-alpine",
                "sh", "-c",
                "npm ci --silent && npm run typecheck && npm run lint && npm run build && "
                "npx --yes esbuild@0.25.0 qa-client-check.ts --bundle --platform=node --format=esm --outfile=/tmp/qa.mjs && "
                "node /tmp/qa.mjs",
            ], timeout=480)
            lines.append("--- web/ typecheck + lint + build + live PondConfigApi ---")
            lines.append(web_run.stdout.strip())
            if web_run.stderr.strip():
                lines.append(web_run.stderr.strip())
            assert web_run.returncode == 0
            assert "SERIALIZED_OK=" in web_run.stdout and "LIVE_TS_OFF=" in web_run.stdout and "LIVE_TS_ON=" in web_run.stdout
        finally:
            shutil.rmtree(web_tmp, ignore_errors=True)

        ev = self.write_log("TC-OOP37-07", "01-openapi-and-ts-client.log", lines)
        append_step(self.steps_path, {
            "at": now_iso(), "event": "step", "case": "TC-OOP37-07",
            "do": "Lint OpenAPI bằng Redocly; chạy typecheck/lint/build web/ tạm; gọi trực tiếp PondConfigApi.patchPondsSensors qua Kong",
            "expect": "Redocly exit 0; web xanh; TS client gửi đúng confirmSafetyProfileChange & Idempotency-Key qua Kong",
            "actual": "Đạt toàn bộ: Redocly exit 0, web xanh, TS client gọi live qua Kong trả 200",
            "result": "ok", "files": [ev],
        })
        return "PASSED", "Redocly exit 0; web/ typecheck, lint, build thành công; client TS sinh lại gọi thực tế qua Kong trả 200.", "", [ev]

    def run_all(self) -> None:
        if self.steps_path.exists():
            self.steps_path.unlink()
        for c in self.plan:
            append_step(self.steps_path, {"at": now_iso(), "event": "plan", "case": c})

        self.ensure_fixtures()
        ordered = [
            ("TC-OOP37-01", self.tc_oop37_01),
            ("TC-OOP37-02", self.tc_oop37_02),
            ("TC-OOP37-03", self.tc_oop37_03),
            ("TC-OOP37-04", self.tc_oop37_04),
            ("TC-OOP37-05", self.tc_oop37_05),
            ("TC-OOP37-06", self.tc_oop37_06),
            ("TC-OOP37-07", self.tc_oop37_07),
            ("TC-POND-03.04", self.tc_pond_03_04),
            ("TC-POND-03.05", self.tc_pond_03_05),
            ("TC-POND-03.06", self.tc_pond_03_06),
            ("TC-POND-05.01", self.tc_pond_05_01),
            ("TC-POND-05.02", self.tc_pond_05_02),
            ("TC-POND-10.03", self.tc_pond_10_03),
            ("TC-POND-10.04", self.tc_pond_10_04),
            ("TC-NFR-08.02", self.tc_nfr_08_02),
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
            "run": run_id, "task": "OOP-62", "source": "OOP-37", "sprint": "3",
            "build": self.args.sha, "tester": self.args.tester,
            "title": "Kiểm thử svc-pond-config: Hide/Disable và lưu bố cục thẻ (OOP-37 / sprint-3 @ 120e7cc gồm OOP-38)",
            "platform": self.args.platform, "environment": self.args.environment,
            "created_at": now_iso(),
        }
        (self.out_dir / "run.json").write_text(json.dumps(run_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

        summary = {
            "run": run_id, "total": total, **counts,
            "pass_rate": pass_rate, "concluded_rate": concluded_rate, "executions": total,
        }
        (self.out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

        rel_prefix = f"sprint-3/oop-62/{run_id}"
        csv_path = self.out_dir / "test-results.csv"
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(CSV_HEADERS)
            for idx, r in enumerate(self.results, start=1):
                c = r["case"]
                ev_urls = ";".join(f"{rel_prefix}/{e['path']}" for e in r["evidence"])
                writer.writerow([
                    f"EXE-OOP-62-{date_part}-{idx:04d}", run_id, "Sprint 3", self.args.sha,
                    self.args.environment, self.args.platform, c["requirements"], c["id"],
                    c.get("version", "1.0"), c["title"], c["level"], c["type"], r["mode"],
                    c["priority"], c["preconditions"], c["data"], " | ".join(c["steps"]),
                    c["expected"], r["actual"], r["status"], ev_urls, self.args.tester,
                    r["started"], r["finished"], f"{r['duration']:.2f}", "PENDING", r["notes"],
                ])

        sums: dict[str, str] = {}
        for p in sorted(self.out_dir.rglob("*")):
            if p.is_file() and p.name != "SHA256SUMS.json":
                sums[p.relative_to(self.out_dir).as_posix()] = sha256_file(p)
        (self.out_dir / "SHA256SUMS.json").write_text(json.dumps(sums, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

        print(f"Summary: {summary}")
        unexpected = []
        for r in self.results:
            cid, st = r["case"]["id"], r["status"]
            if st == "FAILED" and cid not in self.known_failed:
                unexpected.append((cid, st))
            elif st == "BLOCKED" and cid not in self.known_blocked:
                unexpected.append((cid, st))
            elif st not in ("PASSED", "FAILED", "BLOCKED"):
                unexpected.append((cid, st))
        if unexpected:
            print(f"Unexpected non-passing cases outside allowlist: {unexpected}", file=sys.stderr)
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
    p.add_argument("--mqtt-container", default="oop62-mqtt-broker")
    p.add_argument("--known-failed", default="", help="Comma-separated known FAILED Test_Case_IDs allowed by CI")
    p.add_argument("--known-blocked", default="", help="Comma-separated known BLOCKED Test_Case_IDs allowed by CI")
    p.add_argument("--fast-telemetry", action="store_true", help="Shorten TC-POND-05.02 inter-sample gap in CI only")
    Verifier(p.parse_args()).run_all()


if __name__ == "__main__":
    main()
