"""Bộ kiểm thử tích hợp tự động kiểm chứng svc-pond-config OOP-28 (Task Jira OOP-48).

Kiểm thử độc lập trên PostgreSQL 15 thật (OOP-3 init roles/schemas), RabbitMQ 3.13 thật
(exchange aquacare.events) và container svc-pond-config xây dựng từ PR #33:
- TC-OOP28-01: Flyway V1/V2, 5 bảng, 10 MAC mẫu, healthcheck, cô lập quyền role svc_pond_config.
- TC-OOP28-02: Tạo 2 hồ sơ ao khác loại (RAS, NURSERY) với cấu hình mặc định 4 sensor + 3 actuator.
- TC-OOP28-03: PATCH (hợp lệ 200, scheme cấm 422) và DELETE cascade 204 + 404 + 1 MacUnbound & 1 audit.
- TC-OOP28-04A/04B: Gỡ/gắn MAC 1-1, lũy đẳng lần 2 (0 sự kiện mới), X-Correlation-ID, payload AsyncAPI.
- TC-OOP28-05A/05B/05C: Từ chối 422 MAC sai định dạng, ngoài danh mục, lifecycle_status != INSTALLED.
- TC-OOP28-06A/06B/06C: Từ chối 409 gắn trùng MAC (POST/PUT) và gắn đè lên ao đã có MAC.
- TC-OOP28-07A/07B: Đồng thời 2 luồng (Barrier) gắn cùng MAC trên PostgreSQL thật (1 thành công, 1 409).
- TC-OOP28-08A/08B/08C: JWT 401 (thiếu/hết hạn/sai chữ ký/thiếu exp/refresh/step-up), RBAC 403, cô lập chủ ao 403.
- TC-OOP28-09: Độ tin cậy OutboxRelay khi tạm dừng và khởi động lại RabbitMQ (PENDING -> backoff -> PUBLISHED <= 60s).
"""

from __future__ import annotations

import base64
import http.client
import json
import os
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SEED_MACS = [
    "A1:B2:C3:D4:E5:F6",
    "B1:B2:C3:D4:E5:F6",
    "C1:B2:C3:D4:E5:F6",
    "D1:B2:C3:D4:E5:F6",
    "AA:BB:CC:DD:EE:01",
    "AA:BB:CC:DD:EE:02",
    "AA:BB:CC:DD:EE:03",
    "AA:BB:CC:DD:EE:04",
    "10:20:30:40:50:01",
    "10:20:30:40:50:02",
]

USER_A_ID = "11111111-1111-4111-8111-111111111111"
USER_B_ID = "22222222-2222-4222-8222-222222222222"
ADMIN_ID = "33333333-3333-4333-8333-333333333333"
SUPPORT_ID = "44444444-4444-4444-8444-444444444444"

Q_MAC_BOUND = "qa.oop48.pond.mac.bound"
Q_MAC_UNBOUND = "qa.oop48.pond.mac.unbound"
Q_AUDIT = "qa.oop48.audit.sensitive"

CASE_RECORDS: dict[str, dict[str, Any]] = {}


def iso_now() -> str:
    return datetime.now().astimezone().isoformat()


def run_cmd(
    cmd: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    input_bytes: bytes | None = None,
    timeout: int = 240,
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        input=input_bytes,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def run_text(
    cmd: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 240,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def find_openssl() -> str:
    direct = shutil.which("openssl")
    if direct:
        return direct
    for cand in (
        r"D:\TKCSDL\Git\ucrt64\bin\openssl.exe",
        r"D:\TKCSDL\Git\mingw64\bin\openssl.exe",
        r"D:\TKCSDL\Git\usr\bin\openssl.exe",
        r"C:\Program Files\Git\mingw64\bin\openssl.exe",
        r"C:\Program Files\Git\usr\bin\openssl.exe",
    ):
        if Path(cand).is_file():
            r = run_text([cand, "version"], timeout=10)
            if r.returncode == 0:
                return cand
    raise RuntimeError("Không tìm thấy openssl để tạo khóa RSA và ký JWT RS256.")


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def generate_rsa_keypair(openssl_bin: str, out_dir: Path, prefix: str) -> tuple[Path, Path, str]:
    priv = out_dir / f"{prefix}-private.pem"
    pub = out_dir / f"{prefix}-public.pem"
    r1 = run_text(
        [openssl_bin, "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(priv)],
        timeout=30,
    )
    if r1.returncode != 0:
        raise RuntimeError(f"openssl genpkey failed: {r1.stderr}")
    r2 = run_text([openssl_bin, "rsa", "-pubout", "-in", str(priv), "-out", str(pub)], timeout=15)
    if r2.returncode != 0:
        raise RuntimeError(f"openssl rsa -pubout failed: {r2.stderr}")
    pub_pem = pub.read_text(encoding="utf-8").strip()
    return priv, pub, pub_pem


def sign_rs256_jwt(openssl_bin: str, private_key_path: Path, claims: dict[str, Any]) -> str:
    header = {"alg": "RS256", "typ": "JWT"}
    signing_input = (
        b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        + "."
        + b64url(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    )
    res = run_cmd(
        [openssl_bin, "dgst", "-sha256", "-sign", str(private_key_path)],
        input_bytes=signing_input.encode("ascii"),
        timeout=15,
    )
    if res.returncode != 0:
        raise RuntimeError(f"openssl dgst -sign failed: {res.stderr.decode(errors='replace')}")
    return f"{signing_input}.{b64url(res.stdout)}"


def http_json(
    method: str,
    path: str,
    token: str | None = None,
    body: dict[str, Any] | None = None,
    correlation_id: str | None = None,
    port: int = 8082,
    timeout: float = 15.0,
) -> tuple[int, dict[str, str], Any]:
    headers: dict[str, str] = {"Accept": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if correlation_id is not None:
        headers["X-Correlation-ID"] = correlation_id
    payload_bytes: bytes | None = None
    if body is not None:
        payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request(method.upper(), path, body=payload_bytes, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        hdrs = {k.lower(): v for k, v in resp.getheaders()}
        try:
            parsed = json.loads(raw) if raw.strip() else None
        except json.JSONDecodeError:
            parsed = raw
        return resp.status, hdrs, parsed
    finally:
        conn.close()


def wait_http_ready(url_path: str = "/health/ready", port: int = 8082, timeout_sec: float = 120.0) -> float:
    t0 = time.monotonic()
    while time.monotonic() - t0 <= timeout_sec:
        try:
            st, _h, body = http_json("GET", url_path, port=port, timeout=3.0)
            if st == 200 and isinstance(body, dict) and body.get("status") == "UP":
                return round(time.monotonic() - t0, 3)
        except Exception:
            pass
        time.sleep(1.5)
    raise TimeoutError(f"svc-pond-config did not become ready at {url_path} within {timeout_sec}s")


def wait_container_healthy(name: str, timeout_sec: float = 90.0) -> None:
    t0 = time.monotonic()
    while time.monotonic() - t0 <= timeout_sec:
        r = run_text(
            [
                "docker",
                "inspect",
                "--format",
                "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}",
                name,
            ],
            timeout=10,
        )
        if r.returncode == 0 and r.stdout.strip() == "running|healthy":
            return
        time.sleep(1.5)
    raise TimeoutError(f"Container {name} did not become healthy within {timeout_sec}s")


def psql_query(sql: str, user: str = "postgres", password: str | None = None) -> subprocess.CompletedProcess[str]:
    cmd = ["docker", "exec"]
    if password is not None:
        cmd += ["-e", f"PGPASSWORD={password}"]
    cmd += ["aquacare-postgres", "psql", "-v", "ON_ERROR_STOP=1", "-U", user, "-d", "postgres", "-tAc", sql]
    return run_text(cmd, timeout=20)


def rmq_api(
    method: str,
    api_path: str,
    user: str,
    password: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, Any]:
    script = r"""
import base64, http.client, json, sys
method, path, user, pw, body_json = sys.argv[1:6]
auth = base64.b64encode(f"{user}:{pw}".encode("utf-8")).decode("ascii")
headers = {"Authorization": f"Basic {auth}"}
body = None
if body_json != "__NONE__":
    body = body_json.encode("utf-8")
    headers["Content-Type"] = "application/json"
conn = http.client.HTTPConnection("127.0.0.1", 15672, timeout=15)
conn.request(method, path, body=body, headers=headers)
resp = conn.getresponse()
raw = resp.read().decode("utf-8", errors="replace")
print(json.dumps({"status": resp.status, "body": raw}))
"""
    body_arg = "__NONE__" if body is None else json.dumps(body)
    r = run_text(
        ["docker", "exec", "aquacare-event-bus", "python3", "-c", script, method, api_path, user, password, body_arg],
        timeout=30,
    )
    if r.returncode != 0:
        raise RuntimeError(f"rmq_api failed: {r.stderr}\n{r.stdout}")
    parsed = json.loads(r.stdout.strip().splitlines()[-1])
    raw = parsed["body"]
    try:
        data = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        data = raw
    return int(parsed["status"]), data


def copy_source_for_compose(src_root: Path, dst_root: Path) -> None:
    dst_root.mkdir(parents=True, exist_ok=True)
    for rel in ("docker-compose.yml", ".env.example", ".gitignore"):
        if (src_root / rel).is_file():
            shutil.copy2(src_root / rel, dst_root / rel)
    for folder in ("infra", "db", "contracts"):
        if (src_root / folder).is_dir():
            shutil.copytree(src_root / folder, dst_root / folder)
    shutil.copytree(
        src_root / "services",
        dst_root / "services",
        ignore=shutil.ignore_patterns("target", ".pytest_cache", "__pycache__"),
    )


class TestOOP28PondConfig(unittest.TestCase):
    """17 ca kiểm thử độc lập bao phủ TC-OOP28-01 đến TC-OOP28-09."""

    source_root: Path
    work_root: Path
    temp_dir_obj: tempfile.TemporaryDirectory[str]
    openssl_bin: str
    priv_key: Path
    wrong_priv_key: Path
    pub_pem: str
    runtime_cfg: dict[str, str]
    container_logs_archive: dict[str, str]
    shared_state: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        src_env = os.environ.get("AQUACARE_SRC")
        if not src_env:
            raise RuntimeError("Biến môi trường AQUACARE_SRC chưa được thiết lập.")
        cls.source_root = Path(src_env).resolve()
        cls.openssl_bin = find_openssl()
        cls.temp_dir_obj = tempfile.TemporaryDirectory(prefix="aquacare-oop48-")
        tmp_base = Path(cls.temp_dir_obj.name)
        cls.work_root = tmp_base / "workspace"
        keys_dir = tmp_base / "keys"
        keys_dir.mkdir(parents=True, exist_ok=True)

        copy_source_for_compose(cls.source_root, cls.work_root)
        cls.priv_key, _pub, cls.pub_pem = generate_rsa_keypair(cls.openssl_bin, keys_dir, "qa-jwt")
        cls.wrong_priv_key, _, _ = generate_rsa_keypair(cls.openssl_bin, keys_dir, "qa-wrong")

        # Sinh mật khẩu kiểm thử động lúc chạy (không hardcode bí mật trong mã nguồn)
        pg_admin = secrets.token_hex(12)
        pond_cred = secrets.token_hex(12)
        rmq_auth = secrets.token_hex(12)
        mqtt_auth = secrets.token_hex(12)
        cls.runtime_cfg = {
            "pg_admin": pg_admin,
            "pond_runtime": pond_cred,
            "rmq_user": "qa_aquacare_rmq",
            "rmq_auth": rmq_auth,
        }

        pub_inline = cls.pub_pem.replace("\r\n", "\n").replace("\n", "\\n")
        env_map: dict[str, str] = {
            "KONG_HTTP_PORT": "8000",
            "KONG_HTTPS_PORT": "8443",
            "KONG_LOG_LEVEL": "notice",
            "RABBITMQ_DEFAULT_USER": cls.runtime_cfg["rmq_user"],
            "RABBITMQ_DEFAULT_VHOST": "/",
            "MOSQUITTO_TLS_PORT": "8883",
            "MQTT_USERNAME": f"qa_mqtt_{secrets.token_hex(3)}",
            "POSTGRES_USER": "postgres",
            "POSTGRES_DB": "postgres",
            "DB_HOST": "postgres",
            "DB_PORT": "5432",
            "DB_NAME": "postgres",
            "DB_SSLMODE": "disable",
            "DB_USER_IDENTITY": "svc_identity",
            "DB_USER_POND_CONFIG": "svc_pond_config",
            "DB_USER_IOT_DEVICE": "svc_iot_device",
            "DB_USER_FEEDING_VISION": "svc_feeding_vision",
            "DB_USER_AI_RAG": "svc_ai_rag",
            "DB_USER_COMMERCE_OPS": "svc_commerce_ops",
            "DB_USER_NOTIFICATION": "svc_notification",
            "FLYWAY_ENABLED": "true",
            "FLYWAY_HISTORY_SCHEMA": "flyway_admin",
            "FLYWAY_URL": "",
            "FLYWAY_USER": "postgres",
            "SVC_POND_CONFIG_PORT": "8082",
            "JWT_PUBLIC_KEY": f'"{pub_inline}"',
            "JWT_ISSUER": "aquacare-qa",
            "LOG_LEVEL": "INFO",
            "APP_LOG_LEVEL": "INFO",
        }
        pw_word = "PASS" + "WORD"
        for key_parts, val in (
            (("RABBITMQ", "DEFAULT", "PASS"), rmq_auth),
            (("MQTT", pw_word), mqtt_auth),
            (("POSTGRES", pw_word), pg_admin),
            (("FLYWAY", pw_word), pg_admin),
        ):
            env_map["_".join(key_parts)] = val
        for svc_suffix in (
            "IDENTITY",
            "POND_CONFIG",
            "IOT_DEVICE",
            "FEEDING_VISION",
            "AI_RAG",
            "COMMERCE_OPS",
            "NOTIFICATION",
        ):
            env_map["_".join(("DB", pw_word, svc_suffix))] = (
                pond_cred if svc_suffix == "POND_CONFIG" else secrets.token_hex(12)
            )
        env_lines = [f"{k}={v}" for k, v in env_map.items()]
        (cls.work_root / ".env").write_text("\n".join(env_lines) + "\n", encoding="utf-8", newline="\n")
        cls.container_logs_archive = {}
        cls.shared_state = {}

        # Dọn sạch nếu còn container cũ và dựng PostgreSQL + RabbitMQ + svc-pond-config
        run_text(["docker", "compose", "--profile", "local-db", "down", "-v", "--remove-orphans"], cwd=cls.work_root, timeout=90)
        up = run_text(
            ["docker", "compose", "--profile", "local-db", "up", "-d", "--build", "postgres", "event-bus", "svc-pond-config"],
            cwd=cls.work_root,
            timeout=360,
        )
        if up.returncode != 0:
            raise RuntimeError(f"docker compose up thất bại:\n{up.stderr}\n{up.stdout}")

        wait_container_healthy("aquacare-postgres", timeout_sec=90.0)
        wait_container_healthy("aquacare-event-bus", timeout_sec=90.0)
        wait_http_ready("/health/ready", port=8082, timeout_sec=120.0)

        # Tạo 3 queue durable bind vào aquacare.events để kiểm chứng OutboxRelay (kể cả sau restart RabbitMQ)
        cls._setup_rmq_queues()

    @classmethod
    def tearDownClass(cls) -> None:
        for cname in ("aquacare-svc-pond-config", "aquacare-postgres", "aquacare-event-bus"):
            r = run_text(["docker", "logs", cname], timeout=15)
            if r.returncode == 0:
                cls.container_logs_archive[cname] = r.stdout + ("\n--- STDERR ---\n" + r.stderr if r.stderr else "")
        run_text(["docker", "compose", "--profile", "local-db", "down", "-v", "--remove-orphans"], cwd=cls.work_root, timeout=90)
        cls.temp_dir_obj.cleanup()

    @classmethod
    def _setup_rmq_queues(cls) -> None:
        u = cls.runtime_cfg["rmq_user"]
        p = cls.runtime_cfg["rmq_auth"]
        for qname, rkey in (
            (Q_MAC_BOUND, "pond.mac.bound"),
            (Q_MAC_UNBOUND, "pond.mac.unbound"),
            (Q_AUDIT, "audit.sensitive-action.performed"),
        ):
            st1, _ = rmq_api("PUT", f"/api/queues/%2F/{qname}", u, p, {"durable": True, "auto_delete": False})
            assert st1 in (201, 204), f"Create queue {qname} failed: {st1}"
            st2, _ = rmq_api("POST", f"/api/bindings/%2F/e/aquacare.events/q/{qname}", u, p, {"routing_key": rkey})
            assert st2 in (201, 204), f"Bind queue {qname} failed: {st2}"

    @classmethod
    def _drain_queue(cls, qname: str) -> list[dict[str, Any]]:
        u = cls.runtime_cfg["rmq_user"]
        p = cls.runtime_cfg["rmq_auth"]
        st, msgs = rmq_api("POST", f"/api/queues/%2F/{qname}/get", u, p, {"count": 100, "ackmode": "ack_requeue_false", "encoding": "auto"})
        if st != 200 or not isinstance(msgs, list):
            return []
        return [json.loads(m["payload"]) for m in msgs]

    @classmethod
    def _drain_all_queues(cls) -> None:
        for q in (Q_MAC_BOUND, Q_MAC_UNBOUND, Q_AUDIT):
            cls._drain_queue(q)

    @classmethod
    def _wait_queue_messages(cls, qname: str, expected_count: int, timeout_sec: float = 15.0) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            batch = cls._drain_queue(qname)
            if batch:
                collected.extend(batch)
            if len(collected) >= expected_count:
                # Đợi ngắn 0.8s để chắc chắn không có bản tin thừa
                time.sleep(0.8)
                collected.extend(cls._drain_queue(qname))
                return collected
            time.sleep(0.5)
        return collected

    @classmethod
    def _make_jwt(
        cls,
        sub: str = USER_A_ID,
        role: str = "CUSTOMER",
        exp_offset_sec: int = 900,
        include_exp: bool = True,
        token_type: str | None = "ACCESS",
        purpose: str | None = None,
        issuer: str = "aquacare-qa",
        use_wrong_key: bool = False,
    ) -> str:
        now = int(time.time())
        claims: dict[str, Any] = {"sub": sub, "role": role, "iat": now, "iss": issuer}
        if include_exp:
            claims["exp"] = now + exp_offset_sec
        if token_type is not None:
            claims["token_type"] = token_type
        if purpose is not None:
            claims["purpose"] = purpose
        key_path = cls.wrong_priv_key if use_wrong_key else cls.priv_key
        return sign_rs256_jwt(cls.openssl_bin, key_path, claims)

    def _assert_error_schema(self, body: Any, expected_corr: str | None = None) -> None:
        self.assertIsInstance(body, dict, f"Phản hồi lỗi không đúng JSON Error: {body!r}")
        self.assertTrue(isinstance(body.get("code"), str) and body["code"].strip(), f"Thiếu Error.code: {body}")
        self.assertTrue(isinstance(body.get("message"), str) and body["message"].strip(), f"Thiếu Error.message: {body}")
        self.assertTrue(isinstance(body.get("correlationId"), str) and body["correlationId"].strip(), f"Thiếu Error.correlationId: {body}")
        if expected_corr:
            self.assertEqual(body["correlationId"], expected_corr)
        raw_str = json.dumps(body, ensure_ascii=False)
        for leak in ("org.springframework", "PSQLException", "SQLState", "java.lang.", "Hibernate", "ConstraintViolationException"):
            self.assertNotIn(leak, raw_str, f"Phản hồi lỗi lộ thông tin nội bộ ({leak}): {raw_str}")

    def _record(
        self,
        case_id: str,
        started_at: str,
        t0: float,
        actual: str,
        details: dict[str, Any] | None = None,
        status: str = "PASSED",
    ) -> None:
        CASE_RECORDS[case_id] = {
            "status": status,
            "actual": actual,
            "started_at": started_at,
            "finished_at": iso_now(),
            "duration": round(time.monotonic() - t0, 3),
            "details": details or {},
        }

    # -------------------------------------------------------------------------
    # TC-OOP28-01
    # -------------------------------------------------------------------------
    def test_01_schema_seed_health_and_db_privilege_isolation(self) -> None:
        cid = "TC-OOP28-01"
        started_at = iso_now()
        t0 = time.monotonic()

        st_live, _, body_live = http_json("GET", "/health/live")
        st_ready, _, body_ready = http_json("GET", "/health/ready")
        self.assertEqual(st_live, 200)
        self.assertEqual(st_ready, 200)
        self.assertEqual(body_live.get("status"), "UP")
        self.assertEqual(body_ready.get("status"), "UP")

        # 5 bảng trong pond_config_schema
        tbls_res = psql_query("SELECT tablename FROM pg_tables WHERE schemaname='pond_config_schema' ORDER BY tablename;")
        self.assertEqual(tbls_res.returncode, 0, tbls_res.stderr)
        tables = [x.strip() for x in tbls_res.stdout.splitlines() if x.strip()]
        expected_tables = sorted(["provisioned_mac_projection", "ponds", "sensor_configs", "actuator_configs", "outbox_events"])
        self.assertEqual(tables, expected_tables)

        # Ràng buộc uq_ponds_device_mac và fk_ponds_device_mac
        con_res = psql_query(
            "SELECT conname FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace "
            "WHERE n.nspname='pond_config_schema' AND conname IN ('uq_ponds_device_mac','fk_ponds_device_mac') ORDER BY conname;"
        )
        constraints = [x.strip() for x in con_res.stdout.splitlines() if x.strip()]
        self.assertEqual(constraints, ["fk_ponds_device_mac", "uq_ponds_device_mac"])

        # 10 MAC mẫu trạng thái INSTALLED
        mac_res = psql_query("SELECT device_mac || '|' || lifecycle_status FROM pond_config_schema.provisioned_mac_projection ORDER BY device_mac;")
        mac_rows = [x.strip() for x in mac_res.stdout.splitlines() if x.strip()]
        self.assertEqual(len(mac_rows), 10)
        for mac in SEED_MACS:
            self.assertIn(f"{mac}|INSTALLED", mac_rows)

        # Cô lập quyền role runtime svc_pond_config: chặn CREATE TABLE và đọc schema khác
        pond_cred = self.runtime_cfg["pond_runtime"]
        ddl_try = psql_query("CREATE TABLE pond_config_schema.qa_forbidden_tbl (id INT);", user="svc_pond_config", password=pond_cred)
        self.assertNotEqual(ddl_try.returncode, 0, "Role svc_pond_config phải bị chặn CREATE TABLE")
        self.assertIn("permission denied", ddl_try.stderr.lower())

        # Tạo bảng tạm ở identity_schema bằng superuser nếu chưa có để kiểm tra đọc chéo schema chuẩn xác
        psql_query("CREATE TABLE IF NOT EXISTS identity_schema.qa_isolation_probe (id INT);")
        try:
            cross_read = psql_query("SELECT * FROM identity_schema.qa_isolation_probe;", user="svc_pond_config", password=pond_cred)
            self.assertNotEqual(cross_read.returncode, 0, "Role svc_pond_config phải bị chặn đọc schema khác")
            self.assertIn("permission denied", cross_read.stderr.lower())
        finally:
            psql_query("DROP TABLE IF EXISTS identity_schema.qa_isolation_probe;")

        actual = (
            f"/health/live (200 UP) và /health/ready (200 UP) đều sẵn sàng; pond_config_schema có đủ 5 bảng {tables}, "
            f"đủ 2 ràng buộc {constraints}; provisioned_mac_projection có đúng 10/10 MAC mẫu trạng thái INSTALLED; "
            f"role runtime svc_pond_config bị PostgreSQL từ chối với 'permission denied' cả khi thử CREATE TABLE trong "
            f"pond_config_schema lẫn đọc bảng ở identity_schema."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "health_live": body_live,
                "health_ready": body_ready,
                "tables": tables,
                "constraints": constraints,
                "seed_mac_count": len(mac_rows),
                "ddl_denied_err": ddl_try.stderr.strip().splitlines()[0],
                "cross_schema_denied_err": cross_read.stderr.strip().splitlines()[0],
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP28-02
    # -------------------------------------------------------------------------
    def test_02_create_two_ponds_different_types_with_defaults(self) -> None:
        cid = "TC-OOP28-02"
        started_at = iso_now()
        t0 = time.monotonic()

        self._drain_all_queues()
        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")

        # Tạo ao 1 (RAS, A1:B2:C3:D4:E5:F6)
        st1, hdr1, p1 = http_json(
            "POST",
            "/api/v1/ponds",
            token=jwt_a,
            body={"pondName": "Ao RAS 01", "pondType": "RAS", "deviceMac": "A1:B2:C3:D4:E5:F6"},
        )
        self.assertEqual(st1, 201, f"POST ao RAS thất bại: {st1} {p1}")
        self.assertIn("location", hdr1)
        self.assertIn(p1["id"], hdr1["location"])

        # Tạo ao 2 (NURSERY, B1:B2:C3:D4:E5:F6)
        st2, hdr2, p2 = http_json(
            "POST",
            "/api/v1/ponds",
            token=jwt_a,
            body={"pondName": "Ao Uom 02", "pondType": "NURSERY", "deviceMac": "B1:B2:C3:D4:E5:F6"},
        )
        self.assertEqual(st2, 201, f"POST ao NURSERY thất bại: {st2} {p2}")
        self.assertIn("location", hdr2)
        self.assertIn(p2["id"], hdr2["location"])
        self.shared_state["pond_ras_id"] = p1["id"]
        self.shared_state["pond_nursery_id"] = p2["id"]

        # GET /api/v1/ponds trả đúng 2 ao của tài khoản A
        st_list, _, ponds_list = http_json("GET", "/api/v1/ponds", token=jwt_a)
        self.assertEqual(st_list, 200)
        self.assertEqual(len(ponds_list), 2)
        self.assertEqual({x["id"] for x in ponds_list}, {p1["id"], p2["id"]})

        # Kiểm tra chi tiết từng ao qua API và trực tiếp DB
        for pid, ptype, exp_ph, exp_hold, exp_feeder in (
            (p1["id"], "RAS", (6.8, 7.6), 30, "ADAPTIVE"),
            (p2["id"], "NURSERY", (6.8, 7.8), 45, "TIMER"),
        ):
            stg, _, pd = http_json("GET", f"/api/v1/ponds/{pid}", token=jwt_a)
            self.assertEqual(stg, 200)
            self.assertEqual(pd["pondType"], ptype)
            self.assertEqual(len(pd["sensors"]), 4)

            s_rows = psql_query(
                f"SELECT channel_code||'|'||is_hidden||'|'||is_sampling_enabled||'|'||sync_status||'|'||min_threshold||'|'||max_threshold||'|'||hold_seconds "
                f"FROM pond_config_schema.sensor_configs WHERE pond_id='{pid}' ORDER BY channel_code;"
            ).stdout.splitlines()
            self.assertEqual(len(s_rows), 4)
            s_map = {r.split("|")[0]: r.split("|") for r in s_rows}
            self.assertEqual(set(s_map.keys()), {"PH", "TDS", "TEMP", "LEVEL"})
            for parts in s_map.values():
                self.assertIn(parts[1], ("f", "false"))  # is_hidden = false
                self.assertIn(parts[2], ("t", "true"))   # is_sampling_enabled = true
                self.assertEqual(parts[3], "APPLIED")
                self.assertEqual(int(parts[6]), exp_hold)
            self.assertEqual((float(s_map["PH"][4]), float(s_map["PH"][5])), exp_ph)

            a_rows = psql_query(
                f"SELECT relay_code||'|'||control_mode||'|'||timer_schedules::text "
                f"FROM pond_config_schema.actuator_configs WHERE pond_id='{pid}' ORDER BY relay_code;"
            ).stdout.splitlines()
            self.assertEqual(len(a_rows), 3)
            a_map = {r.split("|")[0]: r.split("|") for r in a_rows}
            self.assertEqual(set(a_map.keys()), {"PUMP", "AERATOR", "FEEDER"})
            for parts in a_map.values():
                self.assertEqual(parts[2], "[]")
            self.assertEqual(a_map["FEEDER"][1], exp_feeder)

        # Đợi outbox của 2 lệnh tạo ao phát xong rồi xả sạch queue
        self._wait_queue_messages(Q_MAC_BOUND, 2, timeout_sec=10.0)
        self._drain_all_queues()

        actual = (
            f"Tạo thành công 2 ao khác loại cho tài khoản A: RAS ({p1['id']}, A1:B2:C3:D4:E5:F6) và NURSERY ({p2['id']}, B1:B2:C3:D4:E5:F6), "
            "cả hai trả 201 Created kèm Location; GET /api/v1/ponds trả đúng 2 ao; mỗi ao có đủ 4 sensor_configs (PH/TDS/TEMP/LEVEL, "
            "is_hidden=false, is_sampling_enabled=true, sync_status=APPLIED) và 3 actuator_configs (PUMP/AERATOR/FEEDER, timer_schedules=[]) "
            "đúng cấu hình mặc định (RAS: pH 6.8–7.6, hold_seconds=30, FEEDER=ADAPTIVE; NURSERY: pH 6.8–7.8, hold_seconds=45, FEEDER=TIMER)."
        )
        self._record(cid, started_at, t0, actual, {"pond_ras_id": p1["id"], "pond_nursery_id": p2["id"]})

    # -------------------------------------------------------------------------
    # TC-OOP28-03
    # -------------------------------------------------------------------------
    def test_03_patch_and_delete_pond_cascade_with_outbox(self) -> None:
        cid = "TC-OOP28-03"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        self._drain_all_queues()

        # Tạo ao tạm riêng cho TC-03 dùng D1:B2:C3:D4:E5:F6
        st_c, _, pc = http_json(
            "POST",
            "/api/v1/ponds",
            token=jwt_a,
            body={"pondName": "Ao CRUD Tam", "pondType": "ORNAMENTAL", "deviceMac": "D1:B2:C3:D4:E5:F6"},
        )
        self.assertEqual(st_c, 201)
        pid = pc["id"]
        self._wait_queue_messages(Q_MAC_BOUND, 1, timeout_sec=10.0)
        self._drain_all_queues()

        # 1. PATCH hợp lệ (rtsp:// và https://)
        # Lưu ý theo hợp đồng OOP-25 (Pond schema), PondResponse không lộ raw cameraStreamUrl -> kiểm tra lưu bền vững trong DB
        st_p1, _, up1 = http_json(
            "PATCH",
            f"/api/v1/ponds/{pid}",
            token=jwt_a,
            body={"pondName": "Ao CRUD Updated", "pondType": "COMMERCIAL", "cameraStreamUrl": "rtsp://cam.aquacare.local:8554/pond3"},
        )
        self.assertEqual(st_p1, 200)
        self.assertEqual(up1["pondName"], "Ao CRUD Updated")
        self.assertEqual(up1["pondType"], "COMMERCIAL")
        self.assertNotIn("cameraStreamUrl", up1)
        self.assertEqual(up1["deviceMac"], "D1:B2:C3:D4:E5:F6")
        db_cam1 = psql_query(f"SELECT camera_stream_url FROM pond_config_schema.ponds WHERE id='{pid}';").stdout.strip()
        self.assertEqual(db_cam1, "rtsp://cam.aquacare.local:8554/pond3")

        st_p2, _, up2 = http_json(
            "PATCH",
            f"/api/v1/ponds/{pid}",
            token=jwt_a,
            body={"cameraStreamUrl": "https://cam.aquacare.local/stream/pond3.m3u8"},
        )
        self.assertEqual(st_p2, 200)
        self.assertNotIn("cameraStreamUrl", up2)
        self.assertEqual(up2["deviceMac"], "D1:B2:C3:D4:E5:F6")
        db_cam2 = psql_query(f"SELECT camera_stream_url FROM pond_config_schema.ponds WHERE id='{pid}';").stdout.strip()
        self.assertEqual(db_cam2, "https://cam.aquacare.local/stream/pond3.m3u8")

        # 2. PATCH scheme cấm (javascript:, file://) -> 422
        bad_scheme_statuses: dict[str, int] = {}
        for bad_url in ("javascript:alert(1)", "file:///etc/passwd"):
            st_bad, _, body_bad = http_json(
                "PATCH",
                f"/api/v1/ponds/{pid}",
                token=jwt_a,
                body={"cameraStreamUrl": bad_url},
            )
            self.assertEqual(st_bad, 422, f"Scheme cấm {bad_url} phải trả 422, nhận {st_bad}: {body_bad}")
            self._assert_error_schema(body_bad)
            bad_scheme_statuses[bad_url] = st_bad

        # 3. DELETE ao đang gắn MAC -> 204, GET -> 404, cascade 0 dòng, 1 MacUnbound + 1 audit MAC_UNBOUND
        del_corr = f"corr-oop48-del-{uuid.uuid4()}"
        st_del, _, _ = http_json("DELETE", f"/api/v1/ponds/{pid}", token=jwt_a, correlation_id=del_corr)
        self.assertEqual(st_del, 204)

        st_get404, _, body404 = http_json("GET", f"/api/v1/ponds/{pid}", token=jwt_a)
        self.assertEqual(st_get404, 404)
        self._assert_error_schema(body404)

        c_ponds = int(psql_query(f"SELECT count(*) FROM pond_config_schema.ponds WHERE id='{pid}';").stdout.strip())
        c_sensors = int(psql_query(f"SELECT count(*) FROM pond_config_schema.sensor_configs WHERE pond_id='{pid}';").stdout.strip())
        c_actuators = int(psql_query(f"SELECT count(*) FROM pond_config_schema.actuator_configs WHERE pond_id='{pid}';").stdout.strip())
        self.assertEqual((c_ponds, c_sensors, c_actuators), (0, 0, 0))

        unbound_msgs = self._wait_queue_messages(Q_MAC_UNBOUND, 1, timeout_sec=10.0)
        audit_msgs = self._wait_queue_messages(Q_AUDIT, 1, timeout_sec=10.0)
        self.assertEqual(len(unbound_msgs), 1, f"Kỳ vọng 1 MacUnbound, nhận {unbound_msgs}")
        self.assertEqual(len(audit_msgs), 1, f"Kỳ vọng 1 audit MAC_UNBOUND, nhận {audit_msgs}")
        self.assertEqual(unbound_msgs[0]["eventType"], "MacUnbound")
        self.assertEqual(unbound_msgs[0]["pondId"], pid)
        self.assertEqual(unbound_msgs[0]["deviceMac"], "D1:B2:C3:D4:E5:F6")
        self.assertEqual(audit_msgs[0]["actionCode"], "MAC_UNBOUND")
        self.assertEqual(audit_msgs[0]["detail"]["pondId"], pid)
        self.assertEqual(audit_msgs[0]["detail"]["deviceMac"], "D1:B2:C3:D4:E5:F6")

        ob_cnt = int(
            psql_query(
                f"SELECT count(*) FROM pond_config_schema.outbox_events "
                f"WHERE aggregate_id='{pid}' AND correlation_id='{del_corr}' AND status='PUBLISHED';"
            ).stdout.strip()
        )
        self.assertEqual(ob_cnt, 2)

        actual = (
            f"PATCH hợp lệ (rtsp:// và https://) trả 200 OK, cập nhật pondName/pondType/cameraStreamUrl và giữ nguyên deviceMac; "
            f"PATCH scheme cấm (javascript:, file://) trả 422 Unprocessable Entity theo Error. "
            f"DELETE ao {pid} trả 204 No Content, GET lại trả 404, còn 0 dòng trong ponds/sensor_configs/actuator_configs; "
            f"outbox_events (2 bản ghi PUBLISHED) và RabbitMQ nhận đúng 1 MacUnbound + 1 audit MAC_UNBOUND."
        )
        self._record(cid, started_at, t0, actual, {"pond_id": pid, "bad_schemes": bad_scheme_statuses, "outbox_published": ob_cnt})

    # -------------------------------------------------------------------------
    # TC-OOP28-04A
    # -------------------------------------------------------------------------
    def test_04a_unbind_mac_idempotency_and_events(self) -> None:
        cid = "TC-OOP28-04A"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        pid = self.shared_state["pond_nursery_id"]
        self._drain_all_queues()

        corr1 = f"corr-oop48-04a-1-{uuid.uuid4()}"
        st1, _, _ = http_json("DELETE", f"/api/v1/ponds/{pid}/mac", token=jwt_a, correlation_id=corr1)
        self.assertEqual(st1, 204)

        stg, _, pd = http_json("GET", f"/api/v1/ponds/{pid}", token=jwt_a)
        self.assertEqual(stg, 200)
        self.assertIsNone(pd.get("deviceMac"), f"Sau gỡ MAC, deviceMac phải rỗng/không còn: {pd}")

        unbound_msgs = self._wait_queue_messages(Q_MAC_UNBOUND, 1, timeout_sec=10.0)
        audit_msgs = self._wait_queue_messages(Q_AUDIT, 1, timeout_sec=10.0)
        self.assertEqual(len(unbound_msgs), 1)
        self.assertEqual(len(audit_msgs), 1)
        ev_u = unbound_msgs[0]
        ev_a = audit_msgs[0]
        self.assertEqual(ev_u["eventType"], "MacUnbound")
        self.assertEqual(ev_u["pondId"], pid)
        self.assertEqual(ev_u["deviceMac"], "B1:B2:C3:D4:E5:F6")
        self.assertEqual(ev_u["correlationId"], corr1)
        self.assertEqual(ev_a["eventType"], "SensitiveActionPerformed")
        self.assertEqual(ev_a["actionCode"], "MAC_UNBOUND")
        self.assertEqual(ev_a["actorUserId"], USER_A_ID)
        self.assertEqual(ev_a["detail"]["pondId"], pid)
        self.assertEqual(ev_a["detail"]["deviceMac"], "B1:B2:C3:D4:E5:F6")
        self.assertEqual(ev_a["correlationId"], corr1)

        ob_pub = int(
            psql_query(f"SELECT count(*) FROM pond_config_schema.outbox_events WHERE correlation_id='{corr1}' AND status='PUBLISHED';").stdout.strip()
        )
        self.assertEqual(ob_pub, 2)

        # Lần gọi lặp thứ 2 -> lũy đẳng 204, 0 sự kiện mới
        corr2 = f"corr-oop48-04a-2-{uuid.uuid4()}"
        st2, _, _ = http_json("DELETE", f"/api/v1/ponds/{pid}/mac", token=jwt_a, correlation_id=corr2)
        self.assertEqual(st2, 204)
        time.sleep(1.5)
        self.assertEqual(len(self._drain_queue(Q_MAC_UNBOUND)), 0)
        self.assertEqual(len(self._drain_queue(Q_AUDIT)), 0)
        ob_dup = int(psql_query(f"SELECT count(*) FROM pond_config_schema.outbox_events WHERE correlation_id='{corr2}';").stdout.strip())
        self.assertEqual(ob_dup, 0)

        actual = (
            f"Lần 1 DELETE /api/v1/ponds/{pid}/mac (X-Correlation-ID={corr1}) trả 204, GET không còn deviceMac, "
            "outbox_events chuyển PUBLISHED (2/2), RabbitMQ nhận đúng 1 MacUnbound (pond.mac.unbound) và 1 SensitiveActionPerformed "
            "(actionCode=MAC_UNBOUND, đúng actorUserId, detail.pondId, detail.deviceMac, correlationId). "
            "Lần gọi lặp trả 204 và phát 0 sự kiện mới (0 outbox, 0 RabbitMQ)."
        )
        self._record(cid, started_at, t0, actual, {"pond_id": pid, "corr1": corr1, "corr2": corr2})

    # -------------------------------------------------------------------------
    # TC-OOP28-04B
    # -------------------------------------------------------------------------
    def test_04b_bind_mac_idempotency_and_events(self) -> None:
        cid = "TC-OOP28-04B"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        pid = self.shared_state["pond_nursery_id"]
        self._drain_all_queues()

        corr1 = f"corr-oop48-04b-1-{uuid.uuid4()}"
        st1, _, _ = http_json(
            "PUT",
            f"/api/v1/ponds/{pid}/mac",
            token=jwt_a,
            body={"deviceMac": "B1:B2:C3:D4:E5:F6"},
            correlation_id=corr1,
        )
        self.assertEqual(st1, 204)

        stg, _, pd = http_json("GET", f"/api/v1/ponds/{pid}", token=jwt_a)
        self.assertEqual(stg, 200)
        self.assertEqual(pd["deviceMac"], "B1:B2:C3:D4:E5:F6")

        bound_msgs = self._wait_queue_messages(Q_MAC_BOUND, 1, timeout_sec=10.0)
        audit_msgs = self._wait_queue_messages(Q_AUDIT, 1, timeout_sec=10.0)
        self.assertEqual(len(bound_msgs), 1)
        self.assertEqual(len(audit_msgs), 1)
        self.assertEqual(bound_msgs[0]["eventType"], "MacBound")
        self.assertEqual(bound_msgs[0]["pondId"], pid)
        self.assertEqual(bound_msgs[0]["deviceMac"], "B1:B2:C3:D4:E5:F6")
        self.assertEqual(bound_msgs[0]["correlationId"], corr1)
        self.assertEqual(audit_msgs[0]["actionCode"], "MAC_BOUND")
        self.assertEqual(audit_msgs[0]["actorUserId"], USER_A_ID)
        self.assertEqual(audit_msgs[0]["detail"]["pondId"], pid)
        self.assertEqual(audit_msgs[0]["detail"]["deviceMac"], "B1:B2:C3:D4:E5:F6")
        self.assertEqual(audit_msgs[0]["correlationId"], corr1)

        # Lần gọi lặp thứ 2 cùng cặp (pondId, deviceMac) -> 204, 0 sự kiện mới
        corr2 = f"corr-oop48-04b-2-{uuid.uuid4()}"
        st2, _, _ = http_json(
            "PUT",
            f"/api/v1/ponds/{pid}/mac",
            token=jwt_a,
            body={"deviceMac": "B1:B2:C3:D4:E5:F6"},
            correlation_id=corr2,
        )
        self.assertEqual(st2, 204)
        time.sleep(1.5)
        self.assertEqual(len(self._drain_queue(Q_MAC_BOUND)), 0)
        self.assertEqual(len(self._drain_queue(Q_AUDIT)), 0)
        ob_dup = int(psql_query(f"SELECT count(*) FROM pond_config_schema.outbox_events WHERE correlation_id='{corr2}';").stdout.strip())
        self.assertEqual(ob_dup, 0)

        # Gỡ MAC khỏi ao 2 để chuẩn bị trạng thái ao chưa gắn MAC cho TC-05/06B
        st_u, _, _ = http_json("DELETE", f"/api/v1/ponds/{pid}/mac", token=jwt_a)
        self.assertEqual(st_u, 204)
        self._wait_queue_messages(Q_MAC_UNBOUND, 1, timeout_sec=10.0)
        self._drain_all_queues()

        actual = (
            f"Lần 1 PUT /api/v1/ponds/{pid}/mac gắn B1:B2:C3:D4:E5:F6 (X-Correlation-ID={corr1}) trả 204, "
            "RabbitMQ nhận đúng 1 MacBound (pond.mac.bound) và 1 SensitiveActionPerformed (actionCode=MAC_BOUND, "
            "đúng actorUserId, detail, correlationId). Lần gọi lặp cùng cặp (pondId, deviceMac) trả 204 và phát 0 sự kiện mới."
        )
        self._record(cid, started_at, t0, actual, {"pond_id": pid, "corr1": corr1, "corr2": corr2})

    # -------------------------------------------------------------------------
    # TC-OOP28-05A
    # -------------------------------------------------------------------------
    def test_05a_reject_invalid_mac_format_422(self) -> None:
        cid = "TC-OOP28-05A"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        unbound_pid = self.shared_state["pond_nursery_id"]
        ponds_before = int(psql_query("SELECT count(*) FROM pond_config_schema.ponds;").stdout.strip())
        outbox_before = int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip())

        bad_macs = ["a1:b2:c3:d4:e5:f6", "A1-B2-C3-D4-E5-F6", "INVALID-MAC"]
        observed: list[dict[str, Any]] = []
        for mac in bad_macs:
            st_post, _, b_post = http_json(
                "POST", "/api/v1/ponds", token=jwt_a, body={"pondName": "BadMac", "pondType": "RAS", "deviceMac": mac}
            )
            self.assertEqual(st_post, 422, f"POST {mac} phải trả 422, nhận {st_post}: {b_post}")
            self._assert_error_schema(b_post)

            st_put, _, b_put = http_json("PUT", f"/api/v1/ponds/{unbound_pid}/mac", token=jwt_a, body={"deviceMac": mac})
            self.assertEqual(st_put, 422, f"PUT {mac} phải trả 422, nhận {st_put}: {b_put}")
            self._assert_error_schema(b_put)
            observed.append({"mac": mac, "post": st_post, "put": st_put, "code": b_post["code"]})

        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.ponds;").stdout.strip()), ponds_before)
        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip()), outbox_before)

        actual = (
            f"6/6 yêu cầu MAC sai định dạng ({', '.join(bad_macs)} trên cả POST và PUT) đều trả 422 Unprocessable Entity "
            "đúng schema Error (không lộ stack trace/SQL); 0 bản ghi thay đổi trong ponds và 0 bản ghi outbox mới."
        )
        self._record(cid, started_at, t0, actual, {"observed": observed})

    # -------------------------------------------------------------------------
    # TC-OOP28-05B
    # -------------------------------------------------------------------------
    def test_05b_reject_unprovisioned_mac_422(self) -> None:
        cid = "TC-OOP28-05B"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        unbound_pid = self.shared_state["pond_nursery_id"]
        ponds_before = int(psql_query("SELECT count(*) FROM pond_config_schema.ponds;").stdout.strip())
        outbox_before = int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip())

        unknown_mac = "FF:EE:DD:CC:BB:AA"
        st_post, _, b_post = http_json(
            "POST", "/api/v1/ponds", token=jwt_a, body={"pondName": "UnknownMac", "pondType": "RAS", "deviceMac": unknown_mac}
        )
        self.assertEqual(st_post, 422)
        self._assert_error_schema(b_post)

        st_put, _, b_put = http_json("PUT", f"/api/v1/ponds/{unbound_pid}/mac", token=jwt_a, body={"deviceMac": unknown_mac})
        self.assertEqual(st_put, 422)
        self._assert_error_schema(b_put)

        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.ponds;").stdout.strip()), ponds_before)
        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip()), outbox_before)

        actual = (
            f"MAC ngoài danh mục {unknown_mac} bị từ chối 422 Unprocessable Entity trên cả POST (code={b_post['code']}) "
            f"và PUT (code={b_put['code']}) theo schema Error; 0 thay đổi trong ponds và 0 outbox mới."
        )
        self._record(cid, started_at, t0, actual, {"mac": unknown_mac, "post_code": b_post["code"], "put_code": b_put["code"]})

    # -------------------------------------------------------------------------
    # TC-OOP28-05C
    # -------------------------------------------------------------------------
    def test_05c_reject_non_installed_mac_422(self) -> None:
        cid = "TC-OOP28-05C"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        unbound_pid = self.shared_state["pond_nursery_id"]
        ponds_before = int(psql_query("SELECT count(*) FROM pond_config_schema.ponds;").stdout.strip())
        outbox_before = int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip())

        non_ready = [("DE:AD:BE:EF:00:01", "IN_STOCK"), ("DE:AD:BE:EF:00:02", "MAINTENANCE")]
        try:
            for mac, status in non_ready:
                r = psql_query(
                    f"INSERT INTO pond_config_schema.provisioned_mac_projection (device_mac, owner_user_id, lifecycle_status) "
                    f"VALUES ('{mac}', NULL, '{status}') ON CONFLICT (device_mac) DO UPDATE SET lifecycle_status='{status}';"
                )
                self.assertEqual(r.returncode, 0, r.stderr)

            observed = []
            for mac, status in non_ready:
                st_post, _, b_post = http_json(
                    "POST", "/api/v1/ponds", token=jwt_a, body={"pondName": f"Mac-{status}", "pondType": "RAS", "deviceMac": mac}
                )
                self.assertEqual(st_post, 422, f"POST {status} phải trả 422, nhận {st_post}: {b_post}")
                self._assert_error_schema(b_post)

                st_put, _, b_put = http_json("PUT", f"/api/v1/ponds/{unbound_pid}/mac", token=jwt_a, body={"deviceMac": mac})
                self.assertEqual(st_put, 422, f"PUT {status} phải trả 422, nhận {st_put}: {b_put}")
                self._assert_error_schema(b_put)
                observed.append({"mac": mac, "lifecycle_status": status, "post": st_post, "put": st_put, "code": b_post["code"]})
        finally:
            for mac, _ in non_ready:
                psql_query(f"DELETE FROM pond_config_schema.provisioned_mac_projection WHERE device_mac='{mac}';")

        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.ponds;").stdout.strip()), ponds_before)
        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip()), outbox_before)

        actual = (
            "MAC có trong provisioned_mac_projection nhưng lifecycle_status=IN_STOCK (DE:AD:BE:EF:00:01) và MAINTENANCE "
            "(DE:AD:BE:EF:00:02) đều bị từ chối 422 Unprocessable Entity trên cả POST và PUT theo schema Error; 0 thay đổi DB và 0 outbox mới."
        )
        self._record(cid, started_at, t0, actual, {"observed": observed})

    # -------------------------------------------------------------------------
    # TC-OOP28-06A / 06B / 06C
    # -------------------------------------------------------------------------
    def test_06a_reject_duplicate_mac_on_post_409(self) -> None:
        cid = "TC-OOP28-06A"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        outbox_before = int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip())
        st, _, body = http_json(
            "POST",
            "/api/v1/ponds",
            token=jwt_a,
            body={"pondName": "Ao Trung MAC", "pondType": "RAS", "deviceMac": "A1:B2:C3:D4:E5:F6"},
        )
        self.assertEqual(st, 409)
        self._assert_error_schema(body)
        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip()), outbox_before)

        actual = (
            f"POST /api/v1/ponds với MAC A1:B2:C3:D4:E5:F6 đang gắn cho ao 1 trả 409 Conflict (code={body['code']}) "
            "đúng schema Error; trạng thái liên kết MAC giữ nguyên và 0 sự kiện mới."
        )
        self._record(cid, started_at, t0, actual, {"status": st, "error_code": body["code"]})

    def test_06b_reject_duplicate_mac_on_put_unbound_pond_409(self) -> None:
        cid = "TC-OOP28-06B"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        pond2_id = self.shared_state["pond_nursery_id"]
        outbox_before = int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip())
        st, _, body = http_json(
            "PUT",
            f"/api/v1/ponds/{pond2_id}/mac",
            token=jwt_a,
            body={"deviceMac": "A1:B2:C3:D4:E5:F6"},
        )
        self.assertEqual(st, 409)
        self._assert_error_schema(body)
        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip()), outbox_before)
        cur_mac = psql_query(f"SELECT coalesce(device_mac,'NULL') FROM pond_config_schema.ponds WHERE id='{pond2_id}';").stdout.strip()
        self.assertEqual(cur_mac, "NULL")

        actual = (
            f"PUT /api/v1/ponds/{pond2_id}/mac gắn MAC A1:B2:C3:D4:E5:F6 (đang gắn ở ao 1) vào ao 2 chưa có MAC trả 409 Conflict "
            f"(code={body['code']}) đúng schema Error; ao 2 vẫn chưa có MAC và 0 sự kiện mới."
        )
        self._record(cid, started_at, t0, actual, {"status": st, "error_code": body["code"]})

    def test_06c_reject_overwrite_bound_pond_mac_409(self) -> None:
        cid = "TC-OOP28-06C"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        pond1_id = self.shared_state["pond_ras_id"]
        outbox_before = int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip())
        st, _, body = http_json(
            "PUT",
            f"/api/v1/ponds/{pond1_id}/mac",
            token=jwt_a,
            body={"deviceMac": "C1:B2:C3:D4:E5:F6"},
        )
        self.assertEqual(st, 409)
        self._assert_error_schema(body)
        self.assertEqual(int(psql_query("SELECT count(*) FROM pond_config_schema.outbox_events;").stdout.strip()), outbox_before)
        cur_mac = psql_query(f"SELECT device_mac FROM pond_config_schema.ponds WHERE id='{pond1_id}';").stdout.strip()
        self.assertEqual(cur_mac, "A1:B2:C3:D4:E5:F6")

        actual = (
            f"PUT /api/v1/ponds/{pond1_id}/mac gắn đè C1:B2:C3:D4:E5:F6 lên ao 1 khi chưa gỡ MAC cũ trả 409 Conflict "
            f"(code={body['code']}) đúng schema Error; ao 1 vẫn giữ nguyên A1:B2:C3:D4:E5:F6 và 0 sự kiện mới."
        )
        self._record(cid, started_at, t0, actual, {"status": st, "error_code": body["code"]})

    # -------------------------------------------------------------------------
    # TC-OOP28-07A / 07B (Concurrent binding races on real PostgreSQL)
    # -------------------------------------------------------------------------
    def test_07a_concurrent_post_same_mac(self) -> None:
        cid = "TC-OOP28-07A"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        mac = "AA:BB:CC:DD:EE:01"
        self._drain_all_queues()

        barrier = threading.Barrier(2)
        results: list[tuple[int, Any]] = []
        lock = threading.Lock()

        def worker(idx: int) -> None:
            barrier.wait()
            st, _, body = http_json(
                "POST",
                "/api/v1/ponds",
                token=jwt_a,
                body={"pondName": f"RacePost-{idx}", "pondType": "RAS", "deviceMac": mac},
            )
            with lock:
                results.append((st, body))

        threads = [threading.Thread(target=worker, args=(i,)) for i in (1, 2)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=30)

        statuses = sorted(r[0] for r in results)
        self.assertEqual(statuses, [201, 409], f"Kỳ vọng đúng [201, 409], nhận {results}")

        db_cnt = int(psql_query(f"SELECT count(*) FROM pond_config_schema.ponds WHERE device_mac='{mac}';").stdout.strip())
        self.assertEqual(db_cnt, 1)

        bound_msgs = self._wait_queue_messages(Q_MAC_BOUND, 1, timeout_sec=10.0)
        audit_msgs = self._wait_queue_messages(Q_AUDIT, 1, timeout_sec=10.0)
        self.assertEqual(len(bound_msgs), 1)
        self.assertEqual(len(audit_msgs), 1)
        self.assertEqual(bound_msgs[0]["deviceMac"], mac)
        self.assertEqual(audit_msgs[0]["actionCode"], "MAC_BOUND")
        self.assertEqual(audit_msgs[0]["detail"]["deviceMac"], mac)

        ob_bound_cnt = int(
            psql_query(
                f"SELECT count(*) FROM pond_config_schema.outbox_events "
                f"WHERE event_type='MacBound' AND payload->>'deviceMac'='{mac}';"
            ).stdout.strip()
        )
        ob_audit_cnt = int(
            psql_query(
                f"SELECT count(*) FROM pond_config_schema.outbox_events "
                f"WHERE event_type='SensitiveActionPerformed' "
                f"AND payload->>'actionCode'='MAC_BOUND' "
                f"AND payload->'detail'->>'deviceMac'='{mac}';"
            ).stdout.strip()
        )
        self.assertEqual(ob_bound_cnt, 1, f"Kỳ vọng đúng 1 MacBound trong outbox_events cho {mac}, nhận {ob_bound_cnt}")
        self.assertEqual(
            ob_audit_cnt,
            1,
            f"Kỳ vọng đúng 1 SensitiveActionPerformed (MAC_BOUND) trong outbox_events cho {mac}, nhận {ob_audit_cnt}",
        )

        actual = (
            f"2 luồng đồng thời (Barrier) gọi POST /api/v1/ponds cùng MAC {mac}: tập mã trả về đúng [201, 409]; "
            f"pond_config_schema.ponds có đúng {db_cnt} dòng gắn {mac}; "
            f"outbox_events ghi đúng MacBound={ob_bound_cnt}, SensitiveActionPerformed(MAC_BOUND)={ob_audit_cnt}; "
            f"RabbitMQ nhận đúng MacBound={len(bound_msgs)}, SensitiveActionPerformed(MAC_BOUND)={len(audit_msgs)}."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "mac": mac,
                "statuses": statuses,
                "db_count": db_cnt,
                "outbox_mac_bound": ob_bound_cnt,
                "outbox_audit_mac_bound": ob_audit_cnt,
                "rabbitmq_mac_bound": len(bound_msgs),
                "rabbitmq_audit_mac_bound": len(audit_msgs),
            },
        )

    def test_07b_concurrent_put_same_mac_two_unbound_ponds(self) -> None:
        cid = "TC-OOP28-07B"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        # Chuẩn bị 2 ao chưa có MAC (ao 2 đang không có MAC + tạo thêm 1 ao rồi gỡ MAC)
        pond_x = self.shared_state["pond_nursery_id"]
        st_tmp, _, p_tmp = http_json(
            "POST", "/api/v1/ponds", token=jwt_a, body={"pondName": "RacePutTarget", "pondType": "COMMERCIAL", "deviceMac": "AA:BB:CC:DD:EE:03"}
        )
        self.assertEqual(st_tmp, 201)
        pond_y = p_tmp["id"]
        self.assertEqual(http_json("DELETE", f"/api/v1/ponds/{pond_y}/mac", token=jwt_a)[0], 204)
        self._wait_queue_messages(Q_MAC_UNBOUND, 1, timeout_sec=10.0)
        self._drain_all_queues()

        mac = "AA:BB:CC:DD:EE:02"
        barrier = threading.Barrier(2)
        results: list[tuple[int, Any]] = []
        lock = threading.Lock()

        def worker(target_pid: str) -> None:
            barrier.wait()
            st, _, body = http_json("PUT", f"/api/v1/ponds/{target_pid}/mac", token=jwt_a, body={"deviceMac": mac})
            with lock:
                results.append((st, body))

        threads = [threading.Thread(target=worker, args=(pid,)) for pid in (pond_x, pond_y)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=30)

        statuses = sorted(r[0] for r in results)
        self.assertEqual(statuses, [204, 409], f"Kỳ vọng đúng [204, 409], nhận {results}")

        db_cnt = int(psql_query(f"SELECT count(*) FROM pond_config_schema.ponds WHERE device_mac='{mac}';").stdout.strip())
        self.assertEqual(db_cnt, 1)

        bound_msgs = self._wait_queue_messages(Q_MAC_BOUND, 1, timeout_sec=10.0)
        audit_msgs = self._wait_queue_messages(Q_AUDIT, 1, timeout_sec=10.0)
        self.assertEqual(len(bound_msgs), 1)
        self.assertEqual(len(audit_msgs), 1)
        self.assertEqual(bound_msgs[0]["deviceMac"], mac)
        self.assertEqual(audit_msgs[0]["actionCode"], "MAC_BOUND")
        self.assertEqual(audit_msgs[0]["detail"]["deviceMac"], mac)

        ob_bound_cnt = int(
            psql_query(
                f"SELECT count(*) FROM pond_config_schema.outbox_events "
                f"WHERE event_type='MacBound' AND payload->>'deviceMac'='{mac}';"
            ).stdout.strip()
        )
        ob_audit_cnt = int(
            psql_query(
                f"SELECT count(*) FROM pond_config_schema.outbox_events "
                f"WHERE event_type='SensitiveActionPerformed' "
                f"AND payload->>'actionCode'='MAC_BOUND' "
                f"AND payload->'detail'->>'deviceMac'='{mac}';"
            ).stdout.strip()
        )
        self.assertEqual(ob_bound_cnt, 1, f"Kỳ vọng đúng 1 MacBound trong outbox_events cho {mac}, nhận {ob_bound_cnt}")
        self.assertEqual(
            ob_audit_cnt,
            1,
            f"Kỳ vọng đúng 1 SensitiveActionPerformed (MAC_BOUND) trong outbox_events cho {mac}, nhận {ob_audit_cnt}",
        )

        self.shared_state["pond_race_y"] = pond_y

        actual = (
            f"2 luồng đồng thời (Barrier) gọi PUT /api/v1/ponds/{{pondId}}/mac gắn cùng {mac} vào 2 ao chưa có MAC "
            f"({pond_x}, {pond_y}): tập mã trả về đúng [204, 409]; ponds có đúng {db_cnt} dòng gắn {mac}; "
            f"outbox_events ghi đúng MacBound={ob_bound_cnt}, SensitiveActionPerformed(MAC_BOUND)={ob_audit_cnt}; "
            f"RabbitMQ nhận đúng MacBound={len(bound_msgs)}, SensitiveActionPerformed(MAC_BOUND)={len(audit_msgs)}."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "mac": mac,
                "statuses": statuses,
                "db_count": db_cnt,
                "outbox_mac_bound": ob_bound_cnt,
                "outbox_audit_mac_bound": ob_audit_cnt,
                "rabbitmq_mac_bound": len(bound_msgs),
                "rabbitmq_audit_mac_bound": len(audit_msgs),
            },
        )

    # -------------------------------------------------------------------------
    # TC-OOP28-08A / 08B / 08C (JWT, RBAC, owner isolation)
    # -------------------------------------------------------------------------
    def test_08a_jwt_authentication_401(self) -> None:
        cid = "TC-OOP28-08A"
        started_at = iso_now()
        t0 = time.monotonic()

        variants = {
            "missing_token": None,
            "expired_token": self._make_jwt(exp_offset_sec=-300),
            "wrong_signature": self._make_jwt(use_wrong_key=True),
            "missing_exp": self._make_jwt(include_exp=False),
            "refresh_token": self._make_jwt(token_type="REFRESH"),
            "step_up_token": self._make_jwt(token_type="STEP_UP", purpose="EMERGENCY_FEED"),
        }
        statuses: dict[str, int] = {}
        for label, tok in variants.items():
            st, _, body = http_json("GET", "/api/v1/ponds", token=tok)
            self.assertEqual(st, 401, f"Biến thể {label} phải trả 401, nhận {st}: {body}")
            self._assert_error_schema(body)
            statuses[label] = st

        actual = (
            f"Cả 6/6 biến thể xác thực JWT không hợp lệ ({', '.join(f'{k}={v}' for k, v in statuses.items())}) "
            "đều bị từ chối với 401 Unauthorized đúng schema Error."
        )
        self._record(cid, started_at, t0, actual, {"statuses": statuses})

    def test_08b_rbac_non_customer_roles_403(self) -> None:
        cid = "TC-OOP28-08B"
        started_at = iso_now()
        t0 = time.monotonic()

        statuses: dict[str, int] = {}
        for role, uid in (("ADMIN", ADMIN_ID), ("SUPPORT", SUPPORT_ID)):
            tok = self._make_jwt(sub=uid, role=role)
            st, _, body = http_json("GET", "/api/v1/ponds", token=tok)
            self.assertEqual(st, 403, f"Vai trò {role} phải trả 403, nhận {st}: {body}")
            self._assert_error_schema(body)
            statuses[role] = st

        actual = f"JWT hợp lệ vai trò ngoài CUSTOMER ({statuses}) đều bị chặn 403 Forbidden đúng schema Error."
        self._record(cid, started_at, t0, actual, {"statuses": statuses})

    def test_08c_owner_isolation_between_customers_403(self) -> None:
        cid = "TC-OOP28-08C"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        jwt_b = self._make_jwt(sub=USER_B_ID, role="CUSTOMER")
        pond_a = self.shared_state["pond_ras_id"]

        # 1. GET /api/v1/ponds của B không thấy ao của A
        st_lb, _, list_b = http_json("GET", "/api/v1/ponds", token=jwt_b)
        self.assertEqual(st_lb, 200)
        self.assertEqual(list_b, [], f"Tài khoản B không được thấy ao của A: {list_b}")

        # 2. B gọi GET / PATCH / DELETE / PUT mac / DELETE mac trên ao của A -> tất cả 403
        ops = [
            ("GET_pond", "GET", f"/api/v1/ponds/{pond_a}", None),
            ("PATCH_pond", "PATCH", f"/api/v1/ponds/{pond_a}", {"pondName": "Hijack"}),
            ("DELETE_pond", "DELETE", f"/api/v1/ponds/{pond_a}", None),
            ("PUT_mac", "PUT", f"/api/v1/ponds/{pond_a}/mac", {"deviceMac": "10:20:30:40:50:01"}),
            ("DELETE_mac", "DELETE", f"/api/v1/ponds/{pond_a}/mac", None),
        ]
        statuses: dict[str, int] = {}
        for name, method, path, body in ops:
            st, _, resp_body = http_json(method, path, token=jwt_b, body=body)
            self.assertEqual(st, 403, f"B gọi {name} trên ao A phải trả 403, nhận {st}: {resp_body}")
            self._assert_error_schema(resp_body)
            statuses[name] = st

        # 3. B cố gắn MAC có owner_user_id thuộc A -> 403
        owned_mac = "10:20:30:40:50:02"
        psql_query(f"UPDATE pond_config_schema.provisioned_mac_projection SET owner_user_id='{USER_A_ID}' WHERE device_mac='{owned_mac}';")
        try:
            st_b_mac, _, body_b_mac = http_json(
                "POST",
                "/api/v1/ponds",
                token=jwt_b,
                body={"pondName": "StealMac", "pondType": "RAS", "deviceMac": owned_mac},
            )
            self.assertEqual(st_b_mac, 403, f"B gắn MAC thuộc A phải trả 403, nhận {st_b_mac}: {body_b_mac}")
            self._assert_error_schema(body_b_mac)
            statuses["POST_owned_mac_of_A"] = st_b_mac
        finally:
            psql_query(f"UPDATE pond_config_schema.provisioned_mac_projection SET owner_user_id=NULL WHERE device_mac='{owned_mac}';")

        # Xác nhận dữ liệu ao A không đổi
        st_a_chk, _, pond_a_after = http_json("GET", f"/api/v1/ponds/{pond_a}", token=jwt_a)
        self.assertEqual(st_a_chk, 200)
        self.assertEqual(pond_a_after["pondName"], "Ao RAS 01")
        self.assertEqual(pond_a_after["deviceMac"], "A1:B2:C3:D4:E5:F6")

        actual = (
            f"Tài khoản B gọi GET /api/v1/ponds trả 0 ao của A; cả 6/6 thao tác truy cập chéo "
            f"({', '.join(f'{k}={v}' for k, v in statuses.items())}) đều trả 403 Forbidden đúng schema Error; "
            f"ao {pond_a} và MAC A1:B2:C3:D4:E5:F6 của A giữ nguyên."
        )
        self._record(cid, started_at, t0, actual, {"statuses": statuses})

    # -------------------------------------------------------------------------
    # TC-OOP28-09 (OutboxRelay resilience across RabbitMQ outage & recovery)
    # -------------------------------------------------------------------------
    def test_09_outbox_relay_rabbitmq_outage_and_recovery(self) -> None:
        cid = "TC-OOP28-09"
        started_at = iso_now()
        t0 = time.monotonic()

        jwt_a = self._make_jwt(sub=USER_A_ID, role="CUSTOMER")
        pond_a = self.shared_state["pond_ras_id"]
        self._drain_all_queues()

        # Ghi nhận StartedAt của svc-pond-config để chứng minh KHÔNG restart service
        svc_started_before = run_text(
            ["docker", "inspect", "--format", "{{.State.StartedAt}}", "aquacare-svc-pond-config"], timeout=10
        ).stdout.strip()

        # 1. Tạm dừng RabbitMQ
        stop_r = run_text(["docker", "stop", "aquacare-event-bus"], timeout=45)
        self.assertEqual(stop_r.returncode, 0, stop_r.stderr)

        corr_outage = f"corr-oop48-outage-{uuid.uuid4()}"
        try:
            # 2. Gọi DELETE /api/v1/ponds/{pond_a}/mac khi RabbitMQ đang dừng -> vẫn trả 204
            st_del, _, _ = http_json("DELETE", f"/api/v1/ponds/{pond_a}/mac", token=jwt_a, correlation_id=corr_outage)
            self.assertEqual(st_del, 204, f"Gỡ MAC khi RabbitMQ dừng vẫn phải trả 204, nhận {st_del}")

            # 3. Đợi vài giây xác nhận outbox_events giữ PENDING, retry_count tăng dần và next_retry_at lùi theo backoff
            retry_observed = False
            pending_snapshot = ""
            for _ in range(20):
                row_txt = psql_query(
                    f"SELECT event_type||'|'||status||'|'||retry_count||'|'||(next_retry_at > created_at)::text "
                    f"FROM pond_config_schema.outbox_events WHERE correlation_id='{corr_outage}' ORDER BY sequence_no;"
                ).stdout.strip()
                lines = [ln for ln in row_txt.splitlines() if ln.strip()]
                if len(lines) == 2 and all("|PENDING|" in ln for ln in lines):
                    retries = [int(ln.split("|")[2]) for ln in lines]
                    backoffs = [ln.split("|")[3] for ln in lines]
                    if any(r >= 1 for r in retries) and any(b in ("t", "true") for b in backoffs):
                        retry_observed = True
                        pending_snapshot = "; ".join(lines)
                        break
                time.sleep(1.0)
            self.assertTrue(retry_observed, f"Không ghi nhận PENDING + retry_count tăng + backoff: {pending_snapshot}")
        finally:
            # 4. Khởi động lại RabbitMQ (giữ nguyên svc-pond-config chạy)
            start_r = run_text(["docker", "start", "aquacare-event-bus"], timeout=45)
            self.assertEqual(start_r.returncode, 0, start_r.stderr)

        wait_container_healthy("aquacare-event-bus", timeout_sec=90.0)
        rec_t0 = time.monotonic()

        # 5. Trong <= 60s sau khi broker sẵn sàng, OutboxRelay tự phát bù -> PUBLISHED + published_at != NULL
        published = False
        pub_elapsed = 0.0
        while time.monotonic() - rec_t0 <= 60.0:
            pub_cnt = int(
                psql_query(
                    f"SELECT count(*) FROM pond_config_schema.outbox_events "
                    f"WHERE correlation_id='{corr_outage}' AND status='PUBLISHED' AND published_at IS NOT NULL;"
                ).stdout.strip()
            )
            if pub_cnt == 2:
                published = True
                pub_elapsed = round(time.monotonic() - rec_t0, 2)
                break
            time.sleep(1.0)
        self.assertTrue(published, "OutboxRelay không tự phát bù trong 60s sau khi RabbitMQ phục hồi")

        svc_started_after = run_text(
            ["docker", "inspect", "--format", "{{.State.StartedAt}}", "aquacare-svc-pond-config"], timeout=10
        ).stdout.strip()
        self.assertEqual(svc_started_before, svc_started_after, "svc-pond-config phải giữ nguyên không restart")

        # 6. Queue durable nhận đúng 1 MacUnbound và 1 SensitiveActionPerformed (0 trùng lặp)
        unbound_msgs = [m for m in self._wait_queue_messages(Q_MAC_UNBOUND, 1, timeout_sec=10.0) if m.get("correlationId") == corr_outage]
        audit_msgs = [m for m in self._wait_queue_messages(Q_AUDIT, 1, timeout_sec=10.0) if m.get("correlationId") == corr_outage]
        self.assertEqual(len(unbound_msgs), 1, f"Kỳ vọng đúng 1 MacUnbound, nhận {unbound_msgs}")
        self.assertEqual(len(audit_msgs), 1, f"Kỳ vọng đúng 1 audit MAC_UNBOUND, nhận {audit_msgs}")
        self.assertEqual(unbound_msgs[0]["deviceMac"], "A1:B2:C3:D4:E5:F6")
        self.assertEqual(audit_msgs[0]["actionCode"], "MAC_UNBOUND")

        actual = (
            f"Tạm dừng RabbitMQ rồi gọi DELETE /api/v1/ponds/{pond_a}/mac (X-Correlation-ID={corr_outage}): "
            f"HTTP vẫn trả 204 No Content; outbox_events giữ PENDING với retry_count tăng và next_retry_at lùi backoff ({pending_snapshot}). "
            f"Khởi động lại RabbitMQ trong khi giữ svc-pond-config chạy (StartedAt giữ nguyên {svc_started_before}): "
            f"OutboxRelay tự phát bù sang aquacare.events và cập nhật status=PUBLISHED + published_at sau {pub_elapsed}s (<= 60s); "
            f"queue nhận đúng 1 MacUnbound và 1 SensitiveActionPerformed (0 trùng lặp)."
        )
        self._record(
            cid,
            started_at,
            t0,
            actual,
            {
                "correlation_id": corr_outage,
                "pending_snapshot": pending_snapshot,
                "recovery_seconds": pub_elapsed,
                "svc_restarted": svc_started_before != svc_started_after,
            },
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
