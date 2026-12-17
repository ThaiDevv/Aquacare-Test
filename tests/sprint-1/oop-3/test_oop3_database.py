"""OOP-15 / OOP-3 [S1-04] Kiểm thử CSDL: 7 schema, 7 tài khoản và bảng telemetry.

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
MIGRATOR = "aquacare_migrator"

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


def selinux_enforcing():
    try:
        return Path("/sys/fs/selinux/enforce").read_text().strip() == "1"
    except OSError:
        return False


# Linux bật SELinux chặn container đọc thư mục bind mount nếu thiếu nhãn :z.
MOUNT_OPTS = "ro,z" if selinux_enforcing() else "ro"
INSERT = ("INSERT INTO telemetry_logs (device_mac, logical_pond_id, channel_code, measured_value, "
          "idempotency_key, recorded_at) VALUES ")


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
                "-v", f"{INIT_DIR}:/docker-entrypoint-initdb.d:{MOUNT_OPTS}", PG_IMAGE)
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
    def flyway_migrate(cls, db="postgres", user="postgres", password=ADMIN_PASSWORD):
        return run("docker", "run", "--rm", "--network", f"container:{cls.pg}",
                   "-v", f"{MIGRATION_DIR}:/flyway/sql:{MOUNT_OPTS}",
                   "-e", f"FLYWAY_URL=jdbc:postgresql://127.0.0.1:5432/{db}",
                   "-e", f"FLYWAY_USER={user}", "-e", f"FLYWAY_PASSWORD={password}",
                   FLYWAY_IMAGE, "-schemas=flyway_admin", "-defaultSchema=flyway_admin",
                   "-table=flyway_history_svc_iot_device", "migrate")

    def psql(self, sql, user="postgres", password=ADMIN_PASSWORD, db="postgres"):
        """Chạy SQL qua TCP (bắt buộc xác thực SCRAM); trả về CompletedProcess."""
        return run("docker", "exec", "-e", f"PGPASSWORD={password}", self.pg,
                   "psql", "-h", self.host, "-U", user, "-d", db,
                   "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-tA", "-c", sql)

    def query(self, sql, user="postgres", db="postgres"):
        r = self.psql(sql, user, ADMIN_PASSWORD if user == "postgres" else PASSWORDS[user], db)
        self.assertEqual(r.returncode, 0, r.stderr)
        return [line.split("|") for line in r.stdout.splitlines() if line]

    def assert_sql_error(self, sql, user, sqlstate, db="postgres"):
        r = self.psql(sql, user, PASSWORDS[user], db)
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
        prefix = f"TEST-{uuid.uuid4()}:1:"
        values = ", ".join(f"('AA:BB:CC:DD:EE:FF', gen_random_uuid(), '{c}', {v}, '{prefix}{c}', now())"
                           for c, v in [("PH", 7.25), ("TDS", 350), ("TEMP", 28.5), ("LEVEL", 1.2)])
        rows = self.query(
            f"BEGIN; {INSERT}{values} RETURNING channel_code, is_offline_synced, ingested_at IS NOT NULL; "
            f"UPDATE telemetry_logs SET measured_value = 7.3 WHERE idempotency_key = '{prefix}PH'; "
            f"DELETE FROM telemetry_logs WHERE idempotency_key LIKE '{prefix}%'; ROLLBACK;", "svc_iot_device")
        self.assertEqual(sorted(r for r in rows if len(r) == 3),
                         [[c, "f", "t"] for c in sorted(["PH", "TDS", "TEMP", "LEVEL"])])

    def test_11_duplicate_idempotency_key_rejected(self):
        key = f"TEST-{uuid.uuid4()}:1:PH"
        insert = ("INSERT INTO telemetry_logs (device_mac, logical_pond_id, channel_code, measured_value, "
                  f"idempotency_key, recorded_at) VALUES ('AA:BB:CC:DD:EE:FF', gen_random_uuid(), 'PH', 7, '{key}', now());")
        self.assert_sql_error(f"BEGIN; {insert} {insert} ROLLBACK;", "svc_iot_device", "23505")

    def test_12_invalid_channel_nan_and_blank_mac_rejected(self):
        for mac, channel, value in [("AA:BB:CC:DD:EE:FF", "DO", "7"),
                                    ("AA:BB:CC:DD:EE:FF", "PH", "'NaN'"),
                                    ("AA:BB:CC:DD:EE:FF", "TEMP", "'Infinity'"),
                                    ("AA:BB:CC:DD:EE:FF", "TDS", "'-Infinity'"),
                                    ("   ", "PH", "7"),
                                    ("", "LEVEL", "1")]:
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
        key = f"TEST-{uuid.uuid4()}:1:PH"
        snapshot = ("SELECT id, device_mac, logical_pond_id, channel_code, measured_value, is_offline_synced, "
                    f"recorded_at, ingested_at FROM telemetry_logs WHERE idempotency_key = '{key}'")
        self.query(f"{INSERT}('AA:BB:CC:DD:EE:FF', gen_random_uuid(), 'PH', 7.1, '{key}', "
                   "'2026-12-17T00:00:00Z')", "svc_iot_device")
        self.addCleanup(self.query, f"DELETE FROM telemetry_logs WHERE idempotency_key = '{key}'", "svc_iot_device")
        before = self.query(snapshot, "svc_iot_device")
        self.assertEqual(len(before), 1)
        r = run("docker", "exec", self.pg, "sh", "/docker-entrypoint-initdb.d/01-init-schemas-roles.sh")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.flyway_migrate()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("up to date", r.stdout)
        self.assertEqual(self.query(snapshot, "svc_iot_device"), before)
        self.assertEqual(self.query("SELECT count(*) FROM pg_roles WHERE rolname LIKE 'svc\\_%'"), [["7"]])

    def test_15_bootstrap_rejects_plaintext_password_in_sql(self):
        r = run("docker", "exec", "-e", "DB_SCRAM_IDENTITY=plain-text", self.pg, "psql", "-U", "postgres",
                "-v", "ON_ERROR_STOP=1", "-f", "/docker-entrypoint-initdb.d/sql/init-schemas-roles.sql")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("only pre-computed SCRAM-SHA-256 verifiers are accepted", r.stderr)

    # --- TC-DB-08: ranh giới phạm vi: PUBLIC, khóa ngoại xuyên schema, bảng của sprint sau ---
    def test_16_public_has_no_privileges_on_service_schemas(self):
        rows = self.query(
            "SELECT n.nspname, a.privilege_type FROM pg_namespace n, aclexplode(n.nspacl) a "
            "WHERE a.grantee = 0 AND (n.nspname LIKE '%\\_schema' AND n.nspname <> 'information_schema' "
            "OR n.nspname IN ('public', 'flyway_admin'))")
        self.assertEqual([r for r in rows if r[1] != "USAGE" or r[0] != "public"], [])
        self.assertEqual(self.query("SELECT has_schema_privilege('public', 'public', 'CREATE')"), [["f"]])

    def test_17_no_cross_schema_foreign_keys(self):
        rows = self.query("SELECT conrelid::regclass, confrelid::regclass FROM pg_constraint WHERE contype = 'f' "
                          "AND connamespace::regnamespace::text LIKE '%\\_schema'")
        self.assertEqual(rows, [])

    def test_18_only_telemetry_logs_created_in_this_sprint(self):
        rows = self.query("SELECT schemaname, tablename FROM pg_tables WHERE schemaname LIKE '%\\_schema' "
                          "AND schemaname <> 'information_schema' ORDER BY 1, 2")
        self.assertEqual(rows, [["iot_device_schema", "telemetry_logs"]])

    # --- TC-DB-09: log_statement=all không ghi mật khẩu hay verifier vào log server ---
    def test_19_bootstrap_under_log_statement_all_leaks_no_secret(self):
        # ALTER SYSTEM không chạy được trong transaction, nên tách từng lệnh.
        self.addCleanup(self.query, "SELECT pg_reload_conf()")
        self.addCleanup(self.query, "ALTER SYSTEM RESET log_statement")
        self.query("ALTER SYSTEM SET log_statement = 'all'")
        self.query("SELECT pg_reload_conf()")
        verifier = self.query("SELECT rolpassword FROM pg_authid WHERE rolname = 'svc_identity'")[0][0]
        start = len(run("docker", "logs", self.pg).stderr)
        r = run("docker", "exec", self.pg, "sh", "/docker-entrypoint-initdb.d/01-init-schemas-roles.sh")
        self.assertEqual(r.returncode, 0, r.stderr)
        new_verifier = self.query("SELECT rolpassword FROM pg_authid WHERE rolname = 'svc_identity'")[0][0]
        log = run("docker", "logs", self.pg).stderr[start:]
        self.assertIn("statement: BEGIN", log)  # chứng minh log_statement=all thật sự bật
        for secret in [*PASSWORDS.values(), verifier, new_verifier, "SCRAM-SHA-256$"]:
            with self.subTest(secret=secret[:20]):
                self.assertFalse(secret in log, f"{secret[:20]}... xuất hiện trong log server")

    # --- TC-DB-10: Flyway chạy bằng DB_MIGRATOR_ROLE riêng ---
    def test_20_dedicated_migrator_role(self):
        db = "oop3_migrator"
        self.query(f"CREATE ROLE {MIGRATOR} LOGIN NOSUPERUSER PASSWORD 'pw_migrator'")
        self.query(f"CREATE DATABASE {db}")  # không chạy được trong cùng transaction với lệnh khác
        r = run("docker", "exec", "-e", f"POSTGRES_DB={db}", "-e", f"DB_MIGRATOR_ROLE={MIGRATOR}", self.pg,
                "sh", "/docker-entrypoint-initdb.d/01-init-schemas-roles.sh")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.flyway_migrate(db, MIGRATOR, "pw_migrator")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.query("SELECT tableowner FROM pg_tables WHERE schemaname = 'iot_device_schema'", db=db),
                         [[MIGRATOR]])
        self.assertEqual(self.query("SELECT schemaname FROM pg_tables WHERE tablename LIKE 'flyway%'", db=db),
                         [["flyway_admin"]])
        key = f"TEST-{uuid.uuid4()}:1:PH"
        self.assertIn(["PH"], self.query(f"BEGIN; {INSERT}('AA:BB:CC:DD:EE:FF', gen_random_uuid(), 'PH', 7, "
                                         f"'{key}', now()) RETURNING channel_code; ROLLBACK;", "svc_iot_device", db))
        self.assert_sql_error("SELECT * FROM flyway_admin.flyway_history_svc_iot_device", "svc_iot_device",
                              "42501", db)
        r = self.flyway_migrate(db, MIGRATOR, "pw_migrator")
        self.assertIn("up to date", r.stdout)
        # Role dịch vụ không được dùng làm migrator.
        r = run("docker", "exec", "-e", f"POSTGRES_DB={db}", "-e", "DB_MIGRATOR_ROLE=svc_iot_device", self.pg,
                "sh", "/docker-entrypoint-initdb.d/01-init-schemas-roles.sh")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('cannot be a service, PostgREST, or PUBLIC role', r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
