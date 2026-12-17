"""OOP-3 [S1-04] Kiểm thử CSDL: 7 schema, 7 tài khoản và bảng telemetry.

Refs: SRS SW-002, SW-ENV-003, NFR-SEC-002 (TC-NFR-06), CON-MICRO-001, §3.5.1, Phụ lục B.2.

Dựng PostgreSQL 15 + pgvector thật trong Docker, chạy db/init/01-init-schemas-roles.sh và
Flyway V1 của svc-iot-device, rồi kiểm tra từng tiêu chí. Chỉ cần Python 3 và Docker:

    python -m unittest discover -s tests/sprint-1/oop-3 -v

AQUACARE_SRC: thư mục gốc chứa db/init và services/ (mặc định: gốc repo này).
"""
import os
import shutil
import subprocess
import time
import unittest
import uuid
from pathlib import Path

SRC = Path(os.environ.get("AQUACARE_SRC", Path(__file__).resolve().parents[3]))
INIT_DIR = SRC / "db" / "init"
MIGRATION_DIR = SRC / "services" / "svc-iot-device" / "src" / "main" / "resources" / "db" / "migration"
PG_IMAGE = "pgvector/pgvector:pg15"
FLYWAY_IMAGE = "flyway/flyway:10"
ADMIN_PASSWORD = "test_admin_pw"

SCHEMA_ROLE = {
    "identity_schema": "svc_identity",
    "pond_config_schema": "svc_pond_config",
    "iot_device_schema": "svc_iot_device",
    "feeding_vision_schema": "svc_feeding_vision",
    "ai_rag_schema": "svc_ai_rag",
    "commerce_ops_schema": "svc_commerce_ops",
    "notification_schema": "svc_notification",
}
# Mật khẩu giả cho container thử; svc_iot_device dùng ký tự đặc biệt của URI.
PASSWORDS = {role: f"pw_{role}" for role in SCHEMA_ROLE.values()}
PASSWORDS["svc_iot_device"] = "P@ss:w/ord#?%03"
ENV_NAME = {role: "DB_PASSWORD_" + role[4:].upper() for role in SCHEMA_ROLE.values()}


def run(*args, env=None):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", env=env)


@unittest.skipUnless(shutil.which("docker"), "cần Docker")
@unittest.skipUnless((INIT_DIR / "01-init-schemas-roles.sh").is_file() and MIGRATION_DIR.is_dir(),
                     f"chưa có code OOP-3 trong {SRC} (đặt AQUACARE_SRC)")
class Oop3DatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pg = f"aquacare-oop3-{uuid.uuid4().hex[:8]}"
        env_args = ["-e", f"POSTGRES_PASSWORD={ADMIN_PASSWORD}"]
        for role, pw in PASSWORDS.items():
            env_args += ["-e", f"{ENV_NAME[role]}={pw}"]
        r = run("docker", "run", "-d", "--name", cls.pg, *env_args,
                "-v", f"{INIT_DIR}:/docker-entrypoint-initdb.d:ro", PG_IMAGE)
        assert r.returncode == 0, r.stderr
        cls.addClassCleanup(run, "docker", "rm", "-f", "-v", cls.pg)
        # Server tạm lúc initdb chỉ nghe unix socket, nên TCP sẵn sàng nghĩa là init đã xong.
        for _ in range(90):
            if run("docker", "exec", cls.pg, "pg_isready", "-h", "127.0.0.1", "-U", "postgres").returncode == 0:
                break
            if run("docker", "inspect", "-f", "{{.State.Running}}", cls.pg).stdout.strip() != "true":
                raise AssertionError("init CSDL thất bại:\n" + run("docker", "logs", cls.pg).stderr)
            time.sleep(1)
        else:
            raise AssertionError("PostgreSQL không sẵn sàng sau 90s")
        # 127.0.0.1 là trust trong image postgres; IP bridge mới đi qua luật scram-sha-256 của pg_hba.
        cls.host = run("docker", "inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}",
                       cls.pg).stdout.strip()
        r = cls.flyway_migrate()
        assert r.returncode == 0, r.stdout + r.stderr

    @classmethod
    def flyway_migrate(cls):
        return run("docker", "run", "--rm", "--network", f"container:{cls.pg}",
                   "-v", f"{MIGRATION_DIR}:/flyway/sql:ro",
                   "-e", "FLYWAY_URL=jdbc:postgresql://127.0.0.1:5432/postgres",
                   "-e", "FLYWAY_USER=postgres", "-e", f"FLYWAY_PASSWORD={ADMIN_PASSWORD}",
                   FLYWAY_IMAGE, "-schemas=flyway_admin", "-defaultSchema=flyway_admin",
                   "-table=flyway_history_svc_iot_device", "migrate")

    def psql(self, sql, user="postgres", password=ADMIN_PASSWORD):
        """Chạy SQL qua TCP (bắt buộc xác thực SCRAM); trả về CompletedProcess."""
        return run("docker", "exec", "-e", f"PGPASSWORD={password}", self.pg,
                   "psql", "-h", self.host, "-U", user, "-d", "postgres",
                   "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-tA", "-c", sql)

    def query(self, sql, user="postgres"):
        r = self.psql(sql, user, ADMIN_PASSWORD if user == "postgres" else PASSWORDS[user])
        self.assertEqual(r.returncode, 0, r.stderr)
        return [line.split("|") for line in r.stdout.splitlines() if line]

    def assert_sql_error(self, sql, user, sqlstate):
        r = self.psql(sql, user, PASSWORDS[user])
        self.assertNotEqual(r.returncode, 0, f"{user} chạy được: {sql}")
        self.assertIn(f"ERROR:  {sqlstate}", r.stderr)

    # --- TC-DB-01: 7 schema nghiệp vụ + flyway_admin ---
    def test_01_seven_business_schemas_and_flyway_admin_exist(self):
        rows = self.query("SELECT nspname FROM pg_namespace WHERE nspname LIKE '%\\_schema' "
                          "AND nspname <> 'information_schema' OR nspname = 'flyway_admin'")
        self.assertEqual({r[0] for r in rows}, set(SCHEMA_ROLE) | {"flyway_admin"})

    # --- TC-DB-02: 7 role đăng nhập, ít quyền, mật khẩu lưu dạng SCRAM ---
    def test_02_seven_least_privilege_login_roles(self):
        rows = self.query("SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolinherit, "
                          "rolbypassrls, left(rolpassword, 14) FROM pg_authid WHERE rolname LIKE 'svc\\_%' ORDER BY 1")
        self.assertEqual([r[0] for r in rows], sorted(SCHEMA_ROLE.values()))
        for r in rows:
            self.assertEqual(r[1:], ["t", "f", "f", "f", "f", "f", "SCRAM-SHA-256$"], r[0])

    def test_03_each_role_logs_in_over_tcp_and_wrong_password_fails(self):
        for role in SCHEMA_ROLE.values():
            with self.subTest(role=role):
                self.assertEqual(self.query("SELECT current_user", role), [[role]])
        r = self.psql("SELECT 1", "svc_identity", "wrong-password")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("password authentication failed", r.stderr)

    # --- TC-DB-03: ma trận quyền 7x7 (TC-NFR-06) ---
    def test_04_privilege_matrix_usage_only_on_own_schema_no_create_anywhere(self):
        rows = self.query(
            "SELECT r.rolname, n.nspname, has_schema_privilege(r.rolname, n.nspname, 'USAGE'), "
            "has_schema_privilege(r.rolname, n.nspname, 'CREATE') FROM pg_roles r CROSS JOIN pg_namespace n "
            "WHERE r.rolname LIKE 'svc\\_%' AND (n.nspname LIKE '%\\_schema' AND n.nspname <> 'information_schema' "
            "OR n.nspname IN ('public', 'flyway_admin'))")
        self.assertEqual(len(rows), 7 * 9)
        for role, schema, usage, create in rows:
            with self.subTest(role=role, schema=schema):
                self.assertEqual(create, "f")
                if schema in SCHEMA_ROLE:
                    self.assertEqual(usage, "t" if SCHEMA_ROLE[schema] == role else "f")
                elif schema == "flyway_admin":
                    self.assertEqual(usage, "f")

    def test_05_cross_schema_access_denied(self):
        self.assert_sql_error("SELECT 1 FROM identity_schema.users", "svc_iot_device", "42501")
        for role in set(SCHEMA_ROLE.values()) - {"svc_iot_device"}:
            with self.subTest(role=role):
                self.assert_sql_error("SELECT count(*) FROM iot_device_schema.telemetry_logs", role, "42501")

    def test_06_service_role_cannot_create_objects(self):
        self.assert_sql_error("CREATE TABLE iot_device_schema.x (id int)", "svc_iot_device", "42501")
        self.assert_sql_error("CREATE TABLE public.x (id int)", "svc_iot_device", "42501")
        self.assert_sql_error("CREATE SCHEMA evil", "svc_iot_device", "42501")

    # --- TC-DB-04: pgvector cho svc_ai_rag ---
    def test_07_pgvector_enabled_and_usable_by_ai_rag(self):
        self.assertEqual(self.query("SELECT extnamespace::regnamespace FROM pg_extension WHERE extname = 'vector'"),
                         [["extensions"]])
        self.assertEqual(self.query("SELECT '[1,2,3]'::vector <-> '[1,2,4]'::vector", "svc_ai_rag"), [["1"]])

    # --- TC-DB-05: bảng telemetry_logs theo ERD B.2 ---
    def test_08_telemetry_logs_columns_match_erd(self):
        rows = self.query("SELECT column_name, data_type, is_nullable FROM information_schema.columns "
                          "WHERE table_schema = 'iot_device_schema' AND table_name = 'telemetry_logs' "
                          "ORDER BY ordinal_position")
        self.assertEqual(rows, [
            ["id", "bigint", "NO"],
            ["device_mac", "character varying", "NO"],
            ["logical_pond_id", "uuid", "NO"],
            ["channel_code", "character varying", "NO"],
            ["measured_value", "double precision", "NO"],
            ["is_offline_synced", "boolean", "NO"],
            ["idempotency_key", "character varying", "NO"],
            ["recorded_at", "timestamp with time zone", "NO"],
            ["ingested_at", "timestamp with time zone", "NO"],
        ])

    def test_09_composite_index_and_unique_idempotency_key(self):
        defs = [r[0] for r in self.query("SELECT indexdef FROM pg_indexes WHERE schemaname = 'iot_device_schema' "
                                         "AND tablename = 'telemetry_logs'")]
        self.assertTrue(any("(logical_pond_id, channel_code, recorded_at DESC)" in d for d in defs), defs)
        self.assertTrue(any(d.startswith("CREATE UNIQUE INDEX") and "(idempotency_key)" in d for d in defs), defs)

    # --- TC-DB-06: svc_iot_device ghi/đọc telemetry, ràng buộc dữ liệu ---
    def test_10_iot_role_dml_and_defaults(self):
        key = f"TEST-{uuid.uuid4()}:1:PH"
        rows = self.query(
            "BEGIN; INSERT INTO telemetry_logs (device_mac, logical_pond_id, channel_code, measured_value, "
            f"idempotency_key, recorded_at) VALUES ('AA:BB:CC:DD:EE:FF', gen_random_uuid(), 'PH', 7.25, '{key}', now()) "
            "RETURNING is_offline_synced, ingested_at IS NOT NULL; "
            f"UPDATE telemetry_logs SET measured_value = 7.3 WHERE idempotency_key = '{key}'; "
            f"DELETE FROM telemetry_logs WHERE idempotency_key = '{key}'; ROLLBACK;", "svc_iot_device")
        self.assertIn(["f", "t"], rows)

    def test_11_duplicate_idempotency_key_rejected(self):
        key = f"TEST-{uuid.uuid4()}:1:PH"
        insert = ("INSERT INTO telemetry_logs (device_mac, logical_pond_id, channel_code, measured_value, "
                  f"idempotency_key, recorded_at) VALUES ('AA:BB:CC:DD:EE:FF', gen_random_uuid(), 'PH', 7, '{key}', now());")
        self.assert_sql_error(f"BEGIN; {insert} {insert} ROLLBACK;", "svc_iot_device", "23505")

    def test_12_invalid_channel_nan_and_blank_mac_rejected(self):
        for mac, channel, value in [("AA:BB:CC:DD:EE:FF", "DO", "7"),
                                    ("AA:BB:CC:DD:EE:FF", "PH", "'NaN'"),
                                    ("AA:BB:CC:DD:EE:FF", "TEMP", "'Infinity'"),
                                    ("   ", "PH", "7")]:
            with self.subTest(mac=mac, channel=channel, value=value):
                self.assert_sql_error(
                    "INSERT INTO telemetry_logs (device_mac, logical_pond_id, channel_code, measured_value, "
                    f"idempotency_key, recorded_at) VALUES ('{mac}', gen_random_uuid(), '{channel}', {value}, "
                    f"'{uuid.uuid4()}', now())", "svc_iot_device", "23514")

    def test_13_service_role_cannot_touch_flyway_history(self):
        self.assertEqual(self.query("SELECT version, success FROM flyway_admin.flyway_history_svc_iot_device "
                                    "WHERE version = '1'"), [["1", "t"]])
        self.assert_sql_error("SELECT * FROM flyway_admin.flyway_history_svc_iot_device", "svc_iot_device", "42501")

    # --- TC-DB-07: chạy lại bootstrap và migration không lỗi, không đổi trạng thái ---
    def test_14_rerun_bootstrap_and_migration_is_idempotent(self):
        r = run("docker", "exec", self.pg, "sh", "/docker-entrypoint-initdb.d/01-init-schemas-roles.sh")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.flyway_migrate()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("up to date", r.stdout)
        self.assertEqual(self.query("SELECT current_user", "svc_iot_device"), [["svc_iot_device"]])
        self.assertEqual(self.query("SELECT count(*) FROM pg_roles WHERE rolname LIKE 'svc\\_%'"), [["7"]])

    def test_15_bootstrap_rejects_plaintext_password_in_sql(self):
        r = run("docker", "exec", "-e", "DB_SCRAM_IDENTITY=plain-text", self.pg, "psql", "-U", "postgres",
                "-v", "ON_ERROR_STOP=1", "-f", "/docker-entrypoint-initdb.d/sql/init-schemas-roles.sql")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("only pre-computed SCRAM-SHA-256 verifiers are accepted", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
