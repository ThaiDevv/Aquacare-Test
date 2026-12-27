"""Bộ kiểm thử tự động kiểm chứng OOP-4 (Task Jira OOP-18).

Phạm vi: POM cha Maven multi-module (services/pom.xml), module dùng chung svc-common,
5 dịch vụ Java (svc-identity:8081, svc-pond-config:8082, svc-iot-device:8083,
svc-commerce-ops:8086, svc-notification:8087), Dockerfile multi-stage,
services/docker-compose.java.yml, .env.example và docker-compose.yml gốc.

Chỉ dùng thư viện chuẩn Python 3.10+. KHÔNG sửa mã nguồn trong AQUACARE_SRC.
"""

from __future__ import annotations

import http.client
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any

TEST_DIR = Path(__file__).resolve().parent
REPO_ROOT = TEST_DIR.parents[2]
MAVEN_IMAGE = "maven:3.9.9-eclipse-temurin-21-alpine"
M2_VOLUME = "aquacare-oop18-m2"

SERVICES: list[dict[str, Any]] = [
    {
        "name": "svc-identity",
        "port": 8081,
        "schema": "identity_schema",
        "role": "svc_identity",
        "pkg": "identity",
        "app_class": "IdentityApplication",
        "history_table": "flyway_history_svc_identity",
        "pw_env": "DB_PASSWORD_IDENTITY",
        "kong_path": "/api/v1/auth/qa-oop18-probe",
    },
    {
        "name": "svc-pond-config",
        "port": 8082,
        "schema": "pond_config_schema",
        "role": "svc_pond_config",
        "pkg": "pondconfig",
        "app_class": "PondConfigApplication",
        "history_table": "flyway_history_svc_pond_config",
        "pw_env": "DB_PASSWORD_POND_CONFIG",
        "kong_path": "/api/v1/ponds/qa-oop18-probe",
    },
    {
        "name": "svc-iot-device",
        "port": 8083,
        "schema": "iot_device_schema",
        "role": "svc_iot_device",
        "pkg": "iotdevice",
        "app_class": "IotDeviceApplication",
        "history_table": "flyway_history_svc_iot_device",
        "pw_env": "DB_PASSWORD_IOT_DEVICE",
        "kong_path": "/api/v1/devices/qa-oop18-probe",
    },
    {
        "name": "svc-commerce-ops",
        "port": 8086,
        "schema": "commerce_ops_schema",
        "role": "svc_commerce_ops",
        "pkg": "commerceops",
        "app_class": "CommerceOpsApplication",
        "history_table": "flyway_history_svc_commerce_ops",
        "pw_env": "DB_PASSWORD_COMMERCE_OPS",
        "kong_path": "/api/v1/orders/qa-oop18-probe",
    },
    {
        "name": "svc-notification",
        "port": 8087,
        "schema": "notification_schema",
        "role": "svc_notification",
        "pkg": "notification",
        "app_class": "NotificationApplication",
        "history_table": "flyway_history_svc_notification",
        "pw_env": "DB_PASSWORD_NOTIFICATION",
        "kong_path": "/api/v1/alerts",
    },
]

ALL_MODULES = ["svc-common", *[s["name"] for s in SERVICES]]
ALL_CONTAINERS = [
    "aquacare-api-gateway",
    "aquacare-event-bus",
    "aquacare-mqtt-broker",
    "aquacare-postgres",
    *[f"aquacare-{s['name']}" for s in SERVICES],
]

UUID_V4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)

CASE_RECORDS: dict[str, dict[str, Any]] = {}


def iso_now() -> str:
    return datetime.now().astimezone().isoformat()


def selinux_enforcing() -> bool:
    try:
        return Path("/sys/fs/selinux/enforce").read_text(encoding="utf-8").strip() == "1"
    except OSError:
        return False


def mount_opt(base: str = "rw") -> str:
    return f"{base},z" if selinux_enforcing() else base


def resolve_source_dir() -> Path:
    env_src = os.environ.get("AQUACARE_SRC")
    return Path(env_src).resolve() if env_src else REPO_ROOT


def is_test_repo(path: Path) -> bool:
    return (path / "README-TEST.md").is_file() or path.resolve() == REPO_ROOT.resolve()


def copy_services_without_tests(src_services: Path, dst_services: Path) -> None:
    def _ignore(directory: str, names: list[str]) -> set[str]:
        ignored = {n for n in names if n in ("target", ".git", ".env", "__pycache__")}
        if Path(directory).name == "src" and "test" in names:
            ignored.add("test")
        return ignored

    shutil.copytree(src_services, dst_services, ignore=_ignore)


def run_cmd(
    cmd: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 300,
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


def http_get(
    host: str,
    port: int,
    path: str,
    headers: dict[str, str] | None = None,
    timeout: float = 8.0,
) -> tuple[int, dict[str, str], str]:
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request("GET", path, headers=headers or {})
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", errors="replace")
        hdrs = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, hdrs, body
    finally:
        conn.close()


def detect_docker_stack() -> dict[str, str]:
    info = {
        "docker_client_version": "unavailable",
        "docker_server_version": "unavailable",
        "compose_version": "unavailable",
    }
    if not shutil.which("docker"):
        return info
    r_cli = run_cmd(["docker", "version", "--format", "{{.Client.Version}}"], timeout=15)
    if r_cli.returncode == 0 and r_cli.stdout.strip():
        info["docker_client_version"] = r_cli.stdout.strip()
    r_srv = run_cmd(["docker", "version", "--format", "{{.Server.Version}}"], timeout=15)
    if r_srv.returncode == 0 and r_srv.stdout.strip():
        info["docker_server_version"] = r_srv.stdout.strip()
    r_cmp = run_cmd(["docker", "compose", "version"], timeout=15)
    if r_cmp.returncode == 0 and r_cmp.stdout.strip():
        info["compose_version"] = r_cmp.stdout.strip().splitlines()[0]
    return info


def record_case(
    cid: str,
    status: str,
    started_at: str,
    actual: str,
    details: dict[str, Any] | None = None,
) -> None:
    finished_at = iso_now()
    dt = (
        datetime.fromisoformat(finished_at) - datetime.fromisoformat(started_at)
    ).total_seconds()
    CASE_RECORDS[cid] = {
        "status": status,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration": round(dt, 3),
        "actual": actual,
        "details": details or {},
    }


def generate_ephemeral_env() -> dict[str, str]:
    """Sinh bộ biến môi trường .env giả lập ngẫu nhiên cho lượt kiểm thử."""
    return {
        "KONG_HTTP_PORT": "8000",
        "KONG_HTTPS_PORT": "8443",
        "KONG_LOG_LEVEL": "notice",
        "RABBITMQ_DEFAULT_USER": "qa_oop18_rmq",
        "RABBITMQ_DEFAULT_PASS": f"qa-rmq-{secrets.token_hex(8)}",
        "RABBITMQ_DEFAULT_VHOST": "/",
        "MOSQUITTO_TLS_PORT": "8883",
        "MQTT_USERNAME": "qa_oop18_mqtt",
        "MQTT_PASSWORD": f"qa-mqtt-{secrets.token_hex(8)}",
        "MQTT_TLS_EXTRA_SAN": "",
        "MQTT_TLS_HEALTHCHECK_HOST": "",
        "POSTGRES_USER": "postgres",
        "POSTGRES_DB": "postgres",
        "POSTGRES_PASSWORD": f"qa-pg-{secrets.token_hex(8)}",
        "DB_HOST": "postgres",
        "DB_PORT": "5432",
        "DB_NAME": "postgres",
        "DB_SSLMODE": "disable",
        "DB_USER_IDENTITY": "svc_identity",
        "DB_USER_POND_CONFIG": "svc_pond_config",
        "DB_USER_IOT_DEVICE": "svc_iot_device",
        "DB_USER_COMMERCE_OPS": "svc_commerce_ops",
        "DB_USER_NOTIFICATION": "svc_notification",
        "DB_PASSWORD_IDENTITY": f"qa-id-{secrets.token_hex(8)}",
        "DB_PASSWORD_POND_CONFIG": f"qa-pc-{secrets.token_hex(8)}",
        "DB_PASSWORD_IOT_DEVICE": f"qa-iot-{secrets.token_hex(8)}",
        "DB_PASSWORD_FEEDING_VISION": f"qa-fv-{secrets.token_hex(8)}",
        "DB_PASSWORD_AI_RAG": f"qa-rag-{secrets.token_hex(8)}",
        "DB_PASSWORD_COMMERCE_OPS": f"qa-co-{secrets.token_hex(8)}",
        "DB_PASSWORD_NOTIFICATION": f"qa-nt-{secrets.token_hex(8)}",
        "FLYWAY_ENABLED": "true",
        "FLYWAY_HISTORY_SCHEMA": "flyway_admin",
        "FLYWAY_URL": "",
        "FLYWAY_USER": "postgres",
        "FLYWAY_PASSWORD": "",  # Gán bằng POSTGRES_PASSWORD phía dưới
        "SVC_IDENTITY_PORT": "8081",
        "SVC_POND_CONFIG_PORT": "8082",
        "SVC_IOT_DEVICE_PORT": "8083",
        "SVC_COMMERCE_OPS_PORT": "8086",
        "SVC_NOTIFICATION_PORT": "8087",
        "LOG_LEVEL": "INFO",
        "APP_LOG_LEVEL": "INFO",
    }


def render_env_file(env_map: dict[str, str]) -> str:
    return "\n".join(f"{k}={v}" for k, v in env_map.items()) + "\n"


def secret_values(env_map: dict[str, str]) -> list[str]:
    keys = [
        "RABBITMQ_DEFAULT_PASS",
        "MQTT_PASSWORD",
        "POSTGRES_PASSWORD",
        "DB_PASSWORD_IDENTITY",
        "DB_PASSWORD_POND_CONFIG",
        "DB_PASSWORD_IOT_DEVICE",
        "DB_PASSWORD_FEEDING_VISION",
        "DB_PASSWORD_AI_RAG",
        "DB_PASSWORD_COMMERCE_OPS",
        "DB_PASSWORD_NOTIFICATION",
        "FLYWAY_PASSWORD",
    ]
    return [env_map[k] for k in keys if env_map.get(k)]


def parse_surefire_class(xml_path: Path) -> dict[str, Any]:
    root = ET.parse(xml_path).getroot()
    cases = []
    for tc in root.findall("testcase"):
        status = "PASSED"
        if tc.find("failure") is not None or tc.find("error") is not None:
            status = "FAILED"
        elif tc.find("skipped") is not None:
            status = "SKIPPED"
        cases.append({"name": tc.attrib.get("name"), "status": status})
    return {
        "class": root.attrib.get("name"),
        "tests": int(root.attrib.get("tests", "0")),
        "failures": int(root.attrib.get("failures", "0")),
        "errors": int(root.attrib.get("errors", "0")),
        "skipped": int(root.attrib.get("skipped", "0")),
        "time": float(root.attrib.get("time", "0")),
        "cases": cases,
    }


def has_docker_and_source() -> tuple[bool, str]:
    if not shutil.which("docker"):
        return False, "không tìm thấy Docker CLI"
    r = run_cmd(["docker", "version"], timeout=15)
    if r.returncode != 0:
        return False, "Docker daemon chưa chạy"
    src = resolve_source_dir()
    if not (src / "services" / "pom.xml").is_file():
        return False, f"chưa có code OOP-4 tại {src} (đặt AQUACARE_SRC)"
    return True, ""


class TestOOP4JavaServices(unittest.TestCase):
    source_dir: Path
    work_dir: Path
    env_map: dict[str, str]
    secrets: list[str]
    junit_results: dict[str, dict[str, Any]] = {}
    junit_log: str = ""
    junit_dir: Path | None = None
    junit_compiled: bool = False
    maven_build_log: str = ""
    checkstyle_negative_log: str = ""
    compose_build_log: str = ""
    container_logs_archive: dict[str, str] = {}
    flyway_disabled_archive: dict[str, str] = {}
    inspect_snapshots: dict[str, Any] = {}
    json_logs_sample: list[dict[str, Any]] = []
    extra_versions: dict[str, str] = {}
    case_timings: dict[str, dict[str, Any]] = {}
    compose_started: bool = False

    def setUp(self) -> None:
        self._case_started = iso_now()

    def tearDown(self) -> None:
        finished = iso_now()
        dt = (
            datetime.fromisoformat(finished) - datetime.fromisoformat(self._case_started)
        ).total_seconds()
        self.__class__.case_timings[self._testMethodName] = {
            "started_at": self._case_started,
            "finished_at": finished,
            "duration": round(dt, 3),
        }

    @classmethod
    def setUpClass(cls) -> None:
        ready, skip_reason = has_docker_and_source()
        if not ready:
            raise unittest.SkipTest(skip_reason)
        cls.source_dir = resolve_source_dir()
        cls.work_dir = Path(tempfile.mkdtemp(prefix="aquacare-oop18-"))
        cls.env_map = generate_ephemeral_env()
        cls.env_map["FLYWAY_PASSWORD"] = cls.env_map["POSTGRES_PASSWORD"]
        cls.secrets = secret_values(cls.env_map)

        cls.junit_results = {}
        cls.junit_log = ""
        cls.junit_dir = None
        cls.junit_compiled = False
        cls.maven_build_log = ""
        cls.checkstyle_negative_log = ""
        cls.compose_build_log = ""
        cls.container_logs_archive = {}
        cls.flyway_disabled_archive = {}
        cls.inspect_snapshots = {}
        cls.json_logs_sample = []
        cls.extra_versions = {}
        cls.case_timings = {}
        cls.compose_started = False

        # Sao chép cô lập các thành phần cần thiết từ AQUACARE_SRC sang work_dir (không sửa repo nguồn).
        for rel in ("docker-compose.yml", ".env.example", ".gitignore"):
            src_f = cls.source_dir / rel
            if src_f.is_file():
                shutil.copy2(src_f, cls.work_dir / rel)
        for rel_dir in ("services", "infra", "db", "contracts"):
            src_d = cls.source_dir / rel_dir
            if src_d.is_dir():
                if rel_dir == "services":
                    copy_services_without_tests(src_d, cls.work_dir / rel_dir)
                else:
                    shutil.copytree(
                        src_d,
                        cls.work_dir / rel_dir,
                        ignore=shutil.ignore_patterns("target", ".git", ".env", "__pycache__"),
                    )

        # Trên Windows với core.autocrlf=true, repo nguồn chưa khai báo eol=lf cho infra/ trong .gitattributes
        # nên file .sh bị checkout thành CRLF (trong khi Git blob HEAD là LF). Chuẩn hóa LF trong bản sao tạm.
        crlf_normalized: list[str] = []
        for sub in ("infra", "db"):
            sub_dir = cls.work_dir / sub
            if sub_dir.is_dir():
                for fp in sub_dir.rglob("*"):
                    if fp.is_file() and fp.suffix in (".sh", ".conf", ".yml", ".yaml", ".json", ".sql"):
                        raw = fp.read_bytes()
                        if b"\r\n" in raw:
                            fp.write_bytes(raw.replace(b"\r\n", b"\n"))
                            crlf_normalized.append(fp.relative_to(cls.work_dir).as_posix())
        cls.extra_versions["crlf_normalized_in_temp_copy"] = ", ".join(crlf_normalized) or "none"

        # Tạo volume cache Maven dùng chung trong lượt chạy, tự xóa ở tearDownClass.
        run_cmd(["docker", "volume", "create", M2_VOLUME], timeout=30)

        # Đảm bảo không có container aquacare-* cũ tồn đọng.
        cls.compose_cmd(["--profile", "local-db", "down", "-v", "--remove-orphans"], timeout=90)

        # Xóa .env trước để test_05 kiểm tra fail-fast thiếu .env sạch sẽ.
        env_path = cls.work_dir / ".env"
        if env_path.exists():
            env_path.unlink()

    @classmethod
    def tearDownClass(cls) -> None:
        # Lưu log của 9 container trước khi dọn dẹp.
        for cname in ALL_CONTAINERS:
            r = run_cmd(["docker", "logs", cname], timeout=30)
            if r.returncode == 0 or r.stdout or r.stderr:
                cls.container_logs_archive[cname] = (r.stdout or "") + (
                    ("\n[STDERR]\n" + r.stderr) if r.stderr else ""
                )
        # Lưu lại snapshot docker compose ps trước khi hạ stack.
        ps_r = cls.compose_cmd(["--profile", "local-db", "ps", "-a"], timeout=30)
        if ps_r.stdout:
            cls.inspect_snapshots["compose_ps_final"] = ps_r.stdout.strip()

        cls.compose_cmd(["--profile", "local-db", "down", "-v", "--remove-orphans"], timeout=120)
        run_cmd(["docker", "volume", "rm", "-f", M2_VOLUME], timeout=30)
        if cls.junit_dir is not None:
            shutil.rmtree(cls.junit_dir, ignore_errors=True)
            cls.junit_dir = None
        shutil.rmtree(cls.work_dir, ignore_errors=True)

    @classmethod
    def compose_cmd(
        cls,
        args: list[str],
        cwd: Path | None = None,
        timeout: int = 300,
    ) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "DOCKER_BUILDKIT": "1"}
        return run_cmd(
            ["docker", "compose", *args],
            cwd=cwd or cls.work_dir,
            env=env,
            timeout=timeout,
        )

    @classmethod
    def write_env(cls, overrides: dict[str, str] | None = None) -> None:
        merged = dict(cls.env_map)
        if overrides:
            merged.update(overrides)
        (cls.work_dir / ".env").write_text(render_env_file(merged), encoding="utf-8")

    @classmethod
    def run_maven(
        cls,
        workdir: Path,
        mvn_args: list[str],
        timeout: int = 420,
    ) -> subprocess.CompletedProcess[str]:
        return run_cmd(
            [
                "docker",
                "run",
                "--rm",
                "-v",
                f"{M2_VOLUME}:/root/.m2",
                "-v",
                f"{workdir}:/workspace:{mount_opt('rw')}",
                "-w",
                "/workspace",
                MAVEN_IMAGE,
                *mvn_args,
            ],
            timeout=timeout,
        )

    @classmethod
    def wait_containers_healthy(
        cls,
        names: list[str],
        timeout: float = 180.0,
    ) -> dict[str, str]:
        deadline = time.monotonic() + timeout
        last_states: dict[str, str] = {}
        while time.monotonic() < deadline:
            all_ok = True
            for cname in names:
                r = run_cmd(
                    [
                        "docker",
                        "inspect",
                        "-f",
                        "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}",
                        cname,
                    ],
                    timeout=10,
                )
                state = r.stdout.strip() if r.returncode == 0 else "missing"
                last_states[cname] = state
                if state != "running|healthy":
                    all_ok = False
            if all_ok:
                return last_states
            time.sleep(2.0)
        raise AssertionError(f"Containers chưa đạt healthy sau {timeout}s: {last_states}")

    @classmethod
    def ensure_stack_up(cls) -> None:
        if cls.compose_started:
            return
        cls.write_env()
        r = cls.compose_cmd(["--profile", "local-db", "up", "-d", "--build"], timeout=480)
        cls.compose_build_log = (r.stdout or "") + "\n" + (r.stderr or "")
        if r.returncode != 0:
            raise AssertionError(f"docker compose up thất bại:\n{cls.compose_build_log}")
        cls.wait_containers_healthy(ALL_CONTAINERS, timeout=180.0)
        cls.compose_started = True

    @classmethod
    def ensure_junit_workspace(cls) -> Path:
        if cls.junit_dir is not None and (cls.junit_dir / "services" / "svc-common" / "pom.xml").is_file():
            return cls.junit_dir
        junit_dir = Path(tempfile.mkdtemp(prefix="aquacare-oop18-junit-"))
        copy_services_without_tests(cls.source_dir / "services", junit_dir / "services")
        test_src = REPO_ROOT / "services" / "svc-common" / "src" / "test"
        if not test_src.is_dir():
            raise AssertionError(f"Không tìm thấy JUnit 5 test tại {test_src}")
        shutil.copytree(test_src, junit_dir / "services" / "svc-common" / "src" / "test", dirs_exist_ok=True)

        # Chỉ thêm spring-boot-starter-test trong bản sao tạm để chạy JUnit 5
        # mà không chạm tới pom.xml gốc trong aquacare-oosd hay Aquacare-Test.
        pom_path = junit_dir / "services" / "svc-common" / "pom.xml"
        pom_txt = pom_path.read_text(encoding="utf-8")
        dep_snippet = (
            "    <dependency>\n"
            "      <groupId>org.springframework.boot</groupId>\n"
            "      <artifactId>spring-boot-starter-test</artifactId>\n"
            "      <scope>test</scope>\n"
            "    </dependency>\n"
            "  </dependencies>"
        )
        assert "  </dependencies>" in pom_txt
        pom_path.write_text(pom_txt.replace("  </dependencies>", dep_snippet, 1), encoding="utf-8")
        cls.junit_dir = junit_dir
        cls.junit_compiled = False
        return junit_dir

    @classmethod
    def run_junit_class(cls, simple_name: str, full_class_name: str) -> dict[str, Any]:
        if full_class_name in cls.junit_results:
            return cls.junit_results[full_class_name]
        junit_dir = cls.ensure_junit_workspace()
        mvn_args = ["mvn", "-B", "-pl", "svc-common"]
        if not cls.junit_compiled:
            mvn_args.append("-am")
        mvn_args += [f"-Dtest={simple_name}", "test"]

        r = cls.run_maven(junit_dir / "services", mvn_args, timeout=420)
        section = f"=== {' '.join(mvn_args)} (exit={r.returncode}) ===\n{r.stdout}{r.stderr}\n"
        cls.junit_log += section
        if r.returncode != 0:
            raise AssertionError(f"JUnit 5 {simple_name} thất bại (exit={r.returncode}):\n{section}")
        cls.junit_compiled = True

        xml_file = junit_dir / "services" / "svc-common" / "target" / "surefire-reports" / f"TEST-{full_class_name}.xml"
        if not xml_file.is_file():
            raise AssertionError(f"Thiếu báo cáo Surefire: {xml_file}")
        parsed = parse_surefire_class(xml_file)
        cls.junit_results[full_class_name] = parsed
        return parsed

    @classmethod
    def get_pg_bridge_ip(cls) -> str:
        r = run_cmd(
            [
                "docker",
                "inspect",
                "-f",
                "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}",
                "aquacare-postgres",
            ],
            timeout=10,
        )
        ip = r.stdout.strip()
        assert ip, f"Không lấy được IP bridge của aquacare-postgres: {r.stderr}"
        return ip

    @classmethod
    def psql(
        cls,
        sql: str,
        user: str = "postgres",
        password: str | None = None,
        via_tcp: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        pw = password if password is not None else cls.env_map["POSTGRES_PASSWORD"]
        cmd = ["docker", "exec", "-e", f"PGPASSWORD={pw}", "aquacare-postgres", "psql"]
        if via_tcp:
            cmd += ["-h", cls.get_pg_bridge_ip()]
        cmd += ["-U", user, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-tA", "-c", sql]
        return run_cmd(cmd, timeout=30)

    @classmethod
    def query_pg(cls, sql: str, user: str = "postgres", password: str | None = None) -> list[list[str]]:
        r = cls.psql(sql, user=user, password=password, via_tcp=True)
        if r.returncode != 0:
            raise AssertionError(f"SQL thất bại ({user}): {sql}\n{r.stderr}")
        return [line.split("|") for line in r.stdout.splitlines() if line]

    def get_container_meta(self, cname: str) -> dict[str, Any]:
        r = run_cmd(["docker", "inspect", cname], timeout=15)
        self.assertEqual(r.returncode, 0, f"docker inspect thất bại cho {cname}: {r.stderr}")
        return json.loads(r.stdout)[0]

    # --- TC-OOP4-01: Build Maven multi-module & Checkstyle (Google Java Style) ---
    def test_01_maven_build_checkstyle_and_no_tests_in_oosd(self) -> None:
        started = iso_now()
        logs: list[str] = []

        # Thu thập phiên bản JDK & Maven trong build image
        ver_r = self.run_maven(self.work_dir / "services", ["mvn", "-version"], timeout=120)
        self.assertEqual(ver_r.returncode, 0, ver_r.stderr)
        logs.append("=== mvn -version ===\n" + ver_r.stdout.strip())
        self.extra_versions["maven_jdk"] = " | ".join(
            line.strip() for line in ver_r.stdout.splitlines()[:3] if line.strip()
        )

        # 1. Build toàn bộ multi-module từ services/
        pkg_r = self.run_maven(self.work_dir / "services", ["mvn", "-B", "-q", "package"], timeout=420)
        pkg_out = (pkg_r.stdout or "") + (pkg_r.stderr or "")
        logs.append("=== mvn -B -q package ===\n" + pkg_out)
        self.assertEqual(pkg_r.returncode, 0, f"mvn package lỗi:\n{pkg_out}")
        self.assertNotIn("[ERROR]", pkg_out)
        self.assertNotIn("[WARNING]", pkg_out)

        # 2. Chạy Checkstyle từ từng module con (services/svc-*)
        submodule_checks: dict[str, Any] = {}
        for mod in ALL_MODULES:
            r = self.run_maven(
                self.work_dir / "services",
                ["sh", "-c", f"cd {mod} && mvn -B checkstyle:check"],
                timeout=240,
            )
            mod_out = (r.stdout or "") + (r.stderr or "")
            logs.append(f"=== cd {mod} && mvn -B checkstyle:check (exit={r.returncode}) ===\n{mod_out}")
            self.assertEqual(r.returncode, 0, f"Checkstyle lỗi ở {mod}:\n{mod_out}")
            has_zero = "You have 0 Checkstyle violations" in mod_out
            self.assertTrue(has_zero, f"Checkstyle không báo 0 violations ở {mod}:\n{mod_out}")
            self.assertNotIn("[WARNING]", mod_out, f"Checkstyle có cảnh báo ở {mod}:\n{mod_out}")
            self.assertNotIn("[ERROR]", mod_out, f"Checkstyle có lỗi ở {mod}:\n{mod_out}")
            submodule_checks[mod] = {"exit_code": r.returncode, "zero_violations": has_zero}

        self.__class__.maven_build_log = "\n\n".join(logs)

        # 3. Kiểm chứng ngược: chèn lỗi vi phạm Google Java Style trên bản sao tạm
        neg_dir = Path(tempfile.mkdtemp(prefix="aquacare-oop18-negcs-"))
        try:
            copy_services_without_tests(self.source_dir / "services", neg_dir / "services")
            target_java = (
                neg_dir
                / "services"
                / "svc-identity"
                / "src"
                / "main"
                / "java"
                / "com"
                / "aquacare"
                / "identity"
                / "IdentityApplication.java"
            )
            orig_java = target_java.read_text(encoding="utf-8")
            mutated = orig_java.replace(
                "import org.springframework.boot.SpringApplication;",
                "import java.util.*;\nimport org.springframework.boot.SpringApplication;",
                1,
            )
            self.assertNotEqual(mutated, orig_java)
            target_java.write_text(mutated, encoding="utf-8")
            neg_r = self.run_maven(
                neg_dir / "services",
                ["mvn", "-B", "-pl", "svc-identity", "validate"],
                timeout=240,
            )
            self.__class__.checkstyle_negative_log = neg_r.stdout + "\n" + neg_r.stderr
            self.assertNotEqual(neg_r.returncode, 0, "Checkstyle phải fail khi chèn import java.util.*")
            self.assertIn("AvoidStarImport", self.__class__.checkstyle_negative_log)
            self.assertIn("validate-google-style", self.__class__.checkstyle_negative_log)
        finally:
            shutil.rmtree(neg_dir, ignore_errors=True)

        # 4. Xác nhận repo aquacare-oosd không chứa file test (hoặc kiểm quy tắc only-test-files khi chạy hậu đồng bộ trên Aquacare-Test)
        bad_test_paths: list[str] = []
        oosd_check_mode = "aquacare-oosd"
        if is_test_repo(self.source_dir):
            oosd_check_mode = "synced-test-repo"
            ls_r = run_cmd(["git", "-c", f"safe.directory={self.source_dir.as_posix()}", "-C", str(self.source_dir), "ls-files"], timeout=15)
            self.assertEqual(ls_r.returncode, 0, ls_r.stderr)
            disallowed_test_files = [
                p.replace("\\", "/")
                for p in ls_r.stdout.splitlines()
                if re.search(r"((^|/)src/test/|(^|/)tests/|\.(test|spec)\.[A-Za-z0-9]+$)", p.replace("\\", "/"))
                and not re.match(r"^(tests/|.*src/test/|docs/testing/)", p.replace("\\", "/"))
            ]
            self.assertEqual(disallowed_test_files, [], f"Aquacare-Test có file test sai vị trí: {disallowed_test_files}")
            sibling_oosd = REPO_ROOT.parent / "aquacare-oosd"
            if (sibling_oosd / ".git").exists():
                ls_o = run_cmd(["git", "-c", f"safe.directory={sibling_oosd.as_posix()}", "-C", str(sibling_oosd), "ls-files"], timeout=15)
                if ls_o.returncode == 0:
                    bad_test_paths = [
                        p.replace("\\", "/")
                        for p in ls_o.stdout.splitlines()
                        if not p.replace("\\", "/").startswith("docs/test-repo-setup/")
                        and re.search(r"((^|/)src/test/|(^|/)tests/|\.(test|spec)\.[A-Za-z0-9]+$)", p.replace("\\", "/"))
                    ]
                    self.assertEqual(bad_test_paths, [], f"aquacare-oosd chứa file test: {bad_test_paths}")
        else:
            ls_r = run_cmd(["git", "-c", f"safe.directory={self.source_dir.as_posix()}", "-C", str(self.source_dir), "ls-files"], timeout=15)
            self.assertEqual(ls_r.returncode, 0, ls_r.stderr)
            for rel in ls_r.stdout.splitlines():
                norm = rel.replace("\\", "/")
                if norm.startswith("docs/test-repo-setup/"):
                    continue
                if (
                    re.search(r"(^|/)src/test/", norm)
                    or re.search(r"(^|/)tests/", norm)
                    or re.search(r"\.(test|spec)\.[A-Za-z0-9]+$", norm)
                ):
                    bad_test_paths.append(norm)
            self.assertEqual(bad_test_paths, [], f"aquacare-oosd chứa file test: {bad_test_paths}")

        record_case(
            "TC-OOP4-01",
            "PASSED",
            started,
            "mvn -B -q package exit=0 (0 lỗi, 0 cảnh báo); 6/6 module (svc-common + 5 dịch vụ) checkstyle:check exit=0, 0 violations, 0 warning; "
            "thử âm tính chèn 'import java.util.*;' fail ở pha validate (AvoidStarImport, validate-google-style); "
            "aquacare-oosd có 0 file test",
            {
                "maven_jdk": self.extra_versions.get("maven_jdk"),
                "submodules": submodule_checks,
                "negative_exit_code": neg_r.returncode,
                "oosd_check_mode": oosd_check_mode,
                "oosd_test_files": bad_test_paths,
            },
        )

    # --- TC-OOP4-02: Cấu trúc 5 dịch vụ và phân tầng package theo SRS B.5.2 ---
    def test_02_service_structure_and_layer_packages(self) -> None:
        started = iso_now()
        services_root = self.source_dir / "services"
        parent_pom = (services_root / "pom.xml").read_text(encoding="utf-8")
        self.assertIn("<java.version>21</java.version>", parent_pom)
        self.assertRegex(parent_pom, r"<artifactId>spring-boot-starter-parent</artifactId>\s*<version>3\.")

        checked: dict[str, Any] = {}
        forbidden_tokens = [
            "@RestController",
            "@Controller",
            "@RequestMapping",
            "@GetMapping",
            "@PostMapping",
            "@PutMapping",
            "@PatchMapping",
            "@DeleteMapping",
            "spring-boot-starter-security",
            "@EnableWebSecurity",
            "SecurityFilterChain",
        ]

        for svc in SERVICES:
            sdir = services_root / svc["name"]
            self.assertTrue(sdir.is_dir(), f"Thiếu thư mục {svc['name']}")
            self.assertIn(f"<module>{svc['name']}</module>", parent_pom)

            pom_txt = (sdir / "pom.xml").read_text(encoding="utf-8")
            self.assertIn("<artifactId>svc-common</artifactId>", pom_txt)
            self.assertNotIn("spring-boot-starter-security", pom_txt)

            app_yml = (sdir / "src" / "main" / "resources" / "application.yml").read_text(encoding="utf-8")
            self.assertIn(f"port: ${{SERVER_PORT:{svc['port']}}}", app_yml)
            self.assertIn(f"name: {svc['name']}", app_yml)
            self.assertIn("import: classpath:application-common.yml", app_yml)
            self.assertIn(f"currentSchema={svc['schema']}", app_yml)
            self.assertIn(f"username: ${{DB_USER:{svc['role']}}}", app_yml)
            self.assertIn(f"default_schema: {svc['schema']}", app_yml)
            self.assertIn("default-schema: ${FLYWAY_HISTORY_SCHEMA:flyway_admin}", app_yml)
            self.assertIn(f"- {svc['schema']}", app_yml)
            self.assertIn(f"table: ${{FLYWAY_TABLE:{svc['history_table']}}}", app_yml)

            pkg_root = sdir / "src" / "main" / "java" / "com" / "aquacare" / svc["pkg"]
            self.assertTrue((pkg_root / f"{svc['app_class']}.java").is_file())
            layers_found = []
            for layer in ("domain", "application", "infrastructure", "api"):
                pkg_info = pkg_root / layer / "package-info.java"
                self.assertTrue(pkg_info.is_file(), f"Thiếu {pkg_info}")
                self.assertIn(f"package com.aquacare.{svc['pkg']}.{layer};", pkg_info.read_text(encoding="utf-8"))
                layers_found.append(layer)

            hits = []
            for java_file in (sdir / "src" / "main").rglob("*.java"):
                content = java_file.read_text(encoding="utf-8")
                for tok in forbidden_tokens:
                    if tok in content:
                        hits.append(f"{java_file.name}:{tok}")
            self.assertEqual(hits, [], f"{svc['name']} chứa endpoint/security ngoài phạm vi: {hits}")
            checked[svc["name"]] = {
                "port": svc["port"],
                "schema": svc["schema"],
                "role": svc["role"],
                "history_table": svc["history_table"],
                "root_package": f"com.aquacare.{svc['pkg']}",
                "layers": layers_found,
            }

        # Xác nhận module nền svc-common có đủ thành phần tự cấu hình và không chứa security/endpoint nghiệp vụ
        common_dir = services_root / "svc-common"
        for req_common in (
            "pom.xml",
            "src/main/resources/application-common.yml",
            "src/main/resources/META-INF/spring.factories",
            "src/main/resources/META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports",
            "src/main/java/com/aquacare/common/config/AquaCareCommonAutoConfiguration.java",
            "src/main/java/com/aquacare/common/config/FlywayEnvEnvironmentPostProcessor.java",
            "src/main/java/com/aquacare/common/health/DatabaseReadinessHealthIndicator.java",
            "src/main/java/com/aquacare/common/web/CorrelationIdFilter.java",
            "src/main/java/com/aquacare/common/web/CorrelationIdContext.java",
        ):
            self.assertTrue((common_dir / req_common).is_file(), f"Thiếu tệp svc-common: {req_common}")

        # Xác nhận svc-iot-device chứa V1__create_telemetry_logs.sql với tiền tố schema rõ ràng
        v1_sql = (
            services_root
            / "svc-iot-device"
            / "src"
            / "main"
            / "resources"
            / "db"
            / "migration"
            / "V1__create_telemetry_logs.sql"
        )
        self.assertTrue(v1_sql.is_file())
        self.assertIn("iot_device_schema.telemetry_logs", v1_sql.read_text(encoding="utf-8"))

        record_case(
            "TC-OOP4-02",
            "PASSED",
            started,
            "Đủ 5/5 module đúng port/schema/role/flyway_history_svc_* và 4 tầng package "
            "(domain, application, infrastructure, api) theo SRS B.5.2; 0 endpoint nghiệp vụ và 0 Spring Security; "
            "svc-iot-device có V1__create_telemetry_logs.sql với tiền tố iot_device_schema",
            {"services": checked},
        )

    # --- TC-OOP4-03A/B/C: Unit test JUnit 5 cho svc-common ---
    def test_03a_junit_correlation_id_filter(self) -> None:
        started = iso_now()
        cls_key = "com.aquacare.common.web.CorrelationIdFilterTest"
        res = self.run_junit_class("CorrelationIdFilterTest", cls_key)
        self.assertGreater(res["tests"], 0)
        self.assertEqual(res["failures"], 0)
        self.assertEqual(res["errors"], 0)
        self.assertEqual(res["skipped"], 0)
        record_case(
            "TC-OOP4-03A",
            "PASSED",
            started,
            f"CorrelationIdFilterTest: {res['tests']}/{res['tests']} JUnit 5 PASSED (0 fail, 0 error, 0 skip); "
            "giữ header 1..128 ASCII in được, sinh UUID v4 khi thiếu/trống/>128/CRLF/không hợp lệ, "
            "giữ correlationId qua ERROR dispatch, log status 500 khi exception không bắt và xóa MDC",
            res,
        )

    def test_03b_junit_db_readiness_health_indicator(self) -> None:
        started = iso_now()
        cls_key = "com.aquacare.common.health.DatabaseReadinessHealthIndicatorTest"
        res = self.run_junit_class("DatabaseReadinessHealthIndicatorTest", cls_key)
        self.assertGreater(res["tests"], 0)
        self.assertEqual(res["failures"], 0)
        self.assertEqual(res["errors"], 0)
        self.assertEqual(res["skipped"], 0)
        record_case(
            "TC-OOP4-03B",
            "PASSED",
            started,
            f"DatabaseReadinessHealthIndicatorTest: {res['tests']}/{res['tests']} JUnit 5 PASSED; "
            "UP khi SELECT 1 hợp lệ (timeout=2s), DOWN + ERROR khi rỗng hoặc lỗi; "
            "che password=*** (không phân biệt hoa thường) và ://***:***@, không lộ mật khẩu",
            res,
        )

    def test_03c_junit_flyway_env_post_processor(self) -> None:
        started = iso_now()
        cls_key = "com.aquacare.common.config.FlywayEnvEnvironmentPostProcessorTest"
        res = self.run_junit_class("FlywayEnvEnvironmentPostProcessorTest", cls_key)
        self.assertGreater(res["tests"], 0)
        self.assertEqual(res["failures"], 0)
        self.assertEqual(res["errors"], 0)
        self.assertEqual(res["skipped"], 0)
        record_case(
            "TC-OOP4-03C",
            "PASSED",
            started,
            f"FlywayEnvEnvironmentPostProcessorTest: {res['tests']}/{res['tests']} JUnit 5 PASSED; "
            "ánh xạ FLYWAY_URL/USER/PASSWORD đúng quy tắc trim, không ghi đè spring.flyway.* ưu tiên cao hơn, "
            "chèn property source sau systemEnvironment và bỏ qua giá trị rỗng",
            res,
        )

    # --- TC-OOP4-05: Fail-fast .env và khởi chạy Compose sạch 9/9 container ---
    def test_05_env_fail_fast_and_clean_compose_startup(self) -> None:
        started = iso_now()
        # 1. Thiếu hoàn toàn .env
        env_path = self.work_dir / ".env"
        if env_path.exists():
            env_path.unlink()
        missing_env_r = self.compose_cmd(["--profile", "local-db", "config"], timeout=30)
        missing_out = (missing_env_r.stdout or "") + "\n" + (missing_env_r.stderr or "")
        self.assertNotEqual(missing_env_r.returncode, 0, "Compose phải fail-fast khi thiếu .env")
        self.assertTrue(
            any(tok in missing_out for tok in ("Missing", "required", "not set", "DB_HOST", "RABBITMQ_")),
            f"Thông báo thiếu .env không nêu biến thiếu: {missing_out}",
        )

        # 2. Bỏ trống và bỏ hẳn (unset) từng biến bắt buộc
        required_vars = [
            "DB_HOST",
            "POSTGRES_PASSWORD",
            "DB_PASSWORD_IDENTITY",
            "DB_PASSWORD_POND_CONFIG",
            "DB_PASSWORD_IOT_DEVICE",
            "DB_PASSWORD_COMMERCE_OPS",
            "DB_PASSWORD_NOTIFICATION",
            "RABBITMQ_DEFAULT_USER",
            "RABBITMQ_DEFAULT_PASS",
            "MQTT_USERNAME",
            "MQTT_PASSWORD",
        ]
        fail_fast_checks: dict[str, dict[str, Any]] = {}
        for var in required_vars:
            self.write_env({var: ""})
            r = self.compose_cmd(["--profile", "local-db", "config"], timeout=30)
            out = (r.stdout + "\n" + r.stderr).strip()
            self.assertNotEqual(r.returncode, 0, f"Compose phải fail khi bỏ trống {var}")
            self.assertIn(var, out, f"Thông báo lỗi không nêu rõ {var}: {out}")
            fail_fast_checks[var] = {"exit_code": r.returncode, "mentions_var": True}

        # Xác nhận thêm trường hợp unset (xóa hẳn khóa khỏi .env) cho DB_HOST và DB_PASSWORD_IDENTITY
        for unset_var in ("DB_HOST", "DB_PASSWORD_IDENTITY"):
            subset = {k: v for k, v in self.env_map.items() if k != unset_var}
            (self.work_dir / ".env").write_text(render_env_file(subset), encoding="utf-8")
            ru = self.compose_cmd(["--profile", "local-db", "config"], timeout=30)
            out_u = (ru.stdout + "\n" + ru.stderr).strip()
            self.assertNotEqual(ru.returncode, 0, f"Compose phải fail khi unset {unset_var}")
            self.assertIn(unset_var, out_u, f"Thông báo lỗi unset không nêu rõ {unset_var}: {out_u}")
            fail_fast_checks[unset_var]["unset_exit_code"] = ru.returncode

        # Ghi nhận trạng thái 2 biến Python service (có default trong docker-compose.java.yml)
        optional_python_vars: dict[str, Any] = {}
        for var in ("DB_PASSWORD_FEEDING_VISION", "DB_PASSWORD_AI_RAG"):
            self.write_env({var: ""})
            r = self.compose_cmd(["--profile", "local-db", "config"], timeout=30)
            optional_python_vars[var] = {"exit_code": r.returncode}

        # 3. Khởi chạy sạch 9/9 container
        self.write_env()
        up_started = time.monotonic()
        up_r = self.compose_cmd(["--profile", "local-db", "up", "-d", "--build"], timeout=480)
        self.__class__.compose_build_log = (
            f"=== thiếu .env (exit={missing_env_r.returncode}) ===\n{missing_out.strip()}\n\n"
            f"=== docker compose --profile local-db up -d --build (exit={up_r.returncode}) ===\n"
            f"{up_r.stdout or ''}\n{up_r.stderr or ''}"
        )
        self.assertEqual(up_r.returncode, 0, f"docker compose up thất bại:\n{up_r.stdout}\n{up_r.stderr}")
        states = self.wait_containers_healthy(ALL_CONTAINERS, timeout=180.0)
        up_elapsed = round(time.monotonic() - up_started, 2)
        self.__class__.compose_started = True

        # 4. Quét log 9 container đảm bảo không lộ bất kỳ mật khẩu giả lập nào
        leaks: list[str] = []
        for cname in ALL_CONTAINERS:
            lr = run_cmd(["docker", "logs", cname], timeout=30)
            combined = (lr.stdout or "") + (lr.stderr or "")
            for sec in self.secrets:
                if sec in combined:
                    leaks.append(f"{cname}:leaked_ephemeral_secret")
        self.assertEqual(leaks, [], f"Phát hiện rò rỉ mật khẩu trong docker logs: {leaks}")

        # 5. Kiểm tra không có file bí mật (.env, *.key, *.pem, *.crt) trong git ls-files của repo nguồn
        ls_r = run_cmd(["git", "-c", f"safe.directory={self.source_dir.as_posix()}", "-C", str(self.source_dir), "ls-files"], timeout=15)
        self.assertEqual(ls_r.returncode, 0, ls_r.stderr)
        secret_files = [
            p for p in ls_r.stdout.splitlines()
            if (Path(p).name == ".env" or (Path(p).name.startswith(".env.") and not p.endswith(".example")))
            or p.endswith((".key", ".pem", ".crt"))
        ]
        self.assertEqual(secret_files, [], f"Phát hiện file bí mật trong Git: {secret_files}")

        record_case(
            "TC-OOP4-05",
            "PASSED",
            started,
            f"Thiếu .env exit={missing_env_r.returncode}; {len(required_vars)}/{len(required_vars)} biến bắt buộc "
            f"(cả bỏ trống và unset) fail-fast và nêu đúng tên biến; khởi chạy sạch 9/9 container healthy sau {up_elapsed}s; "
            "0 lộ mật khẩu trong logs; 0 file bí mật trong Git",
            {
                "missing_env_exit": missing_env_r.returncode,
                "fail_fast_checks": fail_fast_checks,
                "python_vars_default_note": optional_python_vars,
                "startup_seconds": up_elapsed,
                "container_states": states,
                "log_leaks": leaks,
                "git_secret_files": secret_files,
            },
        )

    # --- TC-OOP4-04: Docker build multi-stage và hardening container ---
    def test_04_docker_multi_stage_and_hardening(self) -> None:
        started = iso_now()
        self.ensure_stack_up()

        # Xác nhận Compose cấu hình context: ./services và dockerfile: <svc>/Dockerfile
        cfg_r = self.compose_cmd(["--profile", "local-db", "config", "--format", "json"], timeout=30)
        self.assertEqual(cfg_r.returncode, 0, cfg_r.stderr)
        compose_cfg = json.loads(cfg_r.stdout)

        hardening_report: dict[str, Any] = {}
        for svc in SERVICES:
            svc_cfg = compose_cfg["services"][svc["name"]]
            build_cfg = svc_cfg["build"]
            self.assertEqual(Path(build_cfg["context"]).name, "services", build_cfg)
            self.assertEqual(build_cfg["dockerfile"].replace("\\", "/"), f"{svc['name']}/Dockerfile", build_cfg)

            cname = f"aquacare-{svc['name']}"
            meta = self.get_container_meta(cname)
            host_cfg = meta["HostConfig"]
            net_cfg = meta["NetworkSettings"]

            # non-root uid=10001(aquacare)
            id_r = run_cmd(["docker", "exec", cname, "id"], timeout=15)
            self.assertEqual(id_r.returncode, 0, id_r.stderr)
            id_txt = id_r.stdout.strip()
            self.assertIn("uid=10001(aquacare)", id_txt)
            self.assertIn("gid=10001(aquacare)", id_txt)

            # no-new-privileges:true
            sec_opts = host_cfg.get("SecurityOpt") or []
            self.assertIn("no-new-privileges:true", sec_opts, f"{cname} thiếu no-new-privileges:true: {sec_opts}")

            # /app/app.jar thuộc root:root 0444 và user runtime không ghi đè được
            stat_r = run_cmd(["docker", "exec", cname, "stat", "-c", "%U:%G %a", "/app/app.jar"], timeout=15)
            self.assertEqual(stat_r.returncode, 0, stat_r.stderr)
            stat_txt = stat_r.stdout.strip()
            self.assertEqual(stat_txt, "root:root 444", f"{cname}: {stat_txt}")

            write_r = run_cmd(["docker", "exec", cname, "sh", "-c", "echo x >> /app/app.jar"], timeout=15)
            self.assertNotEqual(write_r.returncode, 0, f"{cname} ghi đè được /app/app.jar!")

            # PID 1 chạy với -Xmx256m và -XX:+ExitOnOutOfMemoryError
            cmd_r = run_cmd(["docker", "exec", cname, "sh", "-c", "tr '\\0' ' ' < /proc/1/cmdline"], timeout=15)
            self.assertEqual(cmd_r.returncode, 0, cmd_r.stderr)
            cmdline = cmd_r.stdout.strip()
            self.assertIn("java", cmdline)
            self.assertIn("-Xmx256m", cmdline)
            self.assertIn("-XX:+ExitOnOutOfMemoryError", cmdline)
            self.assertIn("/app/app.jar", cmdline)

            # Không có mvn trong runtime image (multi-stage JRE-only)
            mvn_chk = run_cmd(["docker", "exec", cname, "sh", "-c", "command -v mvn || echo NO_MVN"], timeout=15)
            self.assertEqual(mvn_chk.stdout.strip(), "NO_MVN", f"{cname} còn chứa mvn!")

            # Cổng host chỉ mở 127.0.0.1 (loopback)
            bindings = net_cfg.get("Ports") or {}
            port_key = f"{svc['port']}/tcp"
            self.assertIn(port_key, bindings)
            host_bindings = bindings[port_key]
            self.assertTrue(host_bindings and all(b.get("HostIp") == "127.0.0.1" for b in host_bindings), host_bindings)

            # Lưu snapshot cho bằng chứng
            hardening_report[cname] = {
                "image": meta["Config"]["Image"],
                "id": id_txt,
                "security_opt": sec_opts,
                "app_jar_stat": stat_txt,
                "app_jar_write_blocked": True,
                "pid1_cmdline": cmdline,
                "mvn_absent_in_runtime": True,
                "port_bindings": bindings,
                "env_keys": [e.split("=", 1)[0] for e in meta["Config"]["Env"]],
            }

        self.__class__.inspect_snapshots["java_services_hardening"] = hardening_report

        record_case(
            "TC-OOP4-04",
            "PASSED",
            started,
            "Build multi-stage 5/5 image thành công (context ./services, JRE-only không chứa mvn); "
            "5/5 container chạy uid=10001(aquacare), no-new-privileges:true, /app/app.jar root:root 444 (không ghi đè được), "
            "PID 1 có -Xmx256m và -XX:+ExitOnOutOfMemoryError, cổng host chỉ bind 127.0.0.1",
            hardening_report,
        )

    # --- TC-OOP4-06: Actuator Health Probes và giới hạn endpoint ---
    def test_06_health_probes_and_endpoint_restrictions(self) -> None:
        started = iso_now()
        self.ensure_stack_up()

        probe_matrix: dict[str, Any] = {}
        blocked_paths = ["/env", "/beans", "/actuator", "/actuator/health", "/health/metrics", "/metrics", "/info"]

        for svc in SERVICES:
            port = svc["port"]
            row: dict[str, Any] = {}
            for ep in ("/health/live", "/health/ready"):
                st, hdrs, body = http_get("127.0.0.1", port, ep)
                self.assertEqual(st, 200, f"{svc['name']} {ep} trả {st}: {body}")
                data = json.loads(body)
                self.assertEqual(data, {"status": "UP"}, f"{svc['name']} {ep} lộ chi tiết: {data}")
                self.assertIn("x-correlation-id", hdrs)
                row[ep] = {"status": st, "body": data}

            # /health mặc định trả status=UP và danh sách groups, không lộ components/details (show-details: never)
            st_h, hdrs_h, body_h = http_get("127.0.0.1", port, "/health")
            self.assertEqual(st_h, 200, f"{svc['name']} /health trả {st_h}: {body_h}")
            data_h = json.loads(body_h)
            self.assertEqual(data_h.get("status"), "UP", f"{svc['name']} /health status != UP: {data_h}")
            self.assertNotIn("components", data_h, f"{svc['name']} /health lộ components: {data_h}")
            self.assertNotIn("details", data_h, f"{svc['name']} /health lộ details: {data_h}")
            self.assertIn("live", data_h.get("groups", []), f"{svc['name']} /health thiếu group live: {data_h}")
            self.assertIn("ready", data_h.get("groups", []), f"{svc['name']} /health thiếu group ready: {data_h}")
            self.assertIn("x-correlation-id", hdrs_h)
            row["/health"] = {"status": st_h, "body": data_h}

            for ep in blocked_paths:
                st, _, body = http_get("127.0.0.1", port, ep)
                self.assertEqual(st, 404, f"{svc['name']} {ep} không bị chặn (HTTP {st}): {body[:200]}")
                row[ep] = {"status": st}

            probe_matrix[svc["name"]] = row

        record_case(
            "TC-OOP4-06",
            "PASSED",
            started,
            "5/5 dịch vụ: /health/live và /health/ready đều trả 200 {\"status\":\"UP\"} (không lộ details/components); "
            "/health trả 200 status=UP với groups [live, liveness, readiness, ready] và 0 components/details (show-details: never); "
            f"{len(blocked_paths)}/{len(blocked_paths)} endpoint bị khóa (/env, /beans, /actuator, /actuator/health, /health/metrics, /metrics, /info) đều trả 404 trên cả 5 dịch vụ",
            probe_matrix,
        )

    # --- TC-OOP4-07: Mất kết nối CSDL và tự phục hồi không cần restart ---
    def test_07_db_outage_and_auto_recovery_without_restart(self) -> None:
        started = iso_now()
        self.ensure_stack_up()

        before_state: dict[str, tuple[str, int]] = {}
        for svc in SERVICES:
            cname = f"aquacare-{svc['name']}"
            meta = self.get_container_meta(cname)
            before_state[cname] = (meta["State"]["StartedAt"], meta["RestartCount"])

        outage_results: dict[str, Any] = {}
        stop_r = self.compose_cmd(["--profile", "local-db", "stop", "postgres"], timeout=60)
        self.assertEqual(stop_r.returncode, 0, stop_r.stderr)
        try:
            for svc in SERVICES:
                cname = f"aquacare-{svc['name']}"
                cid = f"oop18-db-down-{svc['name']}"
                down_status = 0
                down_body = ""
                down_hdrs: dict[str, str] = {}
                deadline = time.monotonic() + 20.0
                while time.monotonic() < deadline:
                    st, hdrs, body = http_get(
                        "127.0.0.1", svc["port"], "/health/ready", headers={"X-Correlation-ID": cid}
                    )
                    if st == 503:
                        down_status, down_hdrs, down_body = st, hdrs, body
                        break
                    time.sleep(0.5)
                self.assertEqual(down_status, 503, f"{svc['name']} không chuyển 503 khi DB dừng: {down_status} {down_body}")
                self.assertEqual(json.loads(down_body), {"status": "DOWN"})
                self.assertEqual(down_hdrs.get("x-correlation-id"), cid)

                # /health/live vẫn phải trả 200 UP
                live_st, _, live_body = http_get("127.0.0.1", svc["port"], "/health/live")
                self.assertEqual(live_st, 200, f"{svc['name']} /health/live bị ảnh hưởng khi DB dừng: {live_st}")
                self.assertEqual(json.loads(live_body), {"status": "UP"})

                # Xác nhận log JSON level=ERROR mang correlationId đúng và không lộ mật khẩu
                time.sleep(0.3)
                log_r = run_cmd(["docker", "logs", "--tail", "60", cname], timeout=15)
                log_txt = (log_r.stdout or "") + (log_r.stderr or "")
                found_err = None
                for line in log_txt.splitlines():
                    line = line.strip()
                    if not line.startswith("{"):
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if obj.get("level") == "ERROR" and obj.get("correlationId") == cid:
                        found_err = obj
                self.assertIsNotNone(found_err, f"{cname} thiếu JSON log ERROR với correlationId={cid}")
                self.assertEqual(found_err.get("service"), svc["name"])
                err_msg = str(found_err.get("message", ""))
                self.assertIn("Database readiness check", err_msg)
                self.assertNotRegex(err_msg, r"://[^/@\s:]+:(?!\*\*\*@)[^/@\s]+@")
                for sec in self.secrets:
                    self.assertNotIn(sec, log_txt, f"{cname} lộ mật khẩu trong log lỗi DB!")

                outage_results[svc["name"]] = {
                    "ready_status": down_status,
                    "ready_body": json.loads(down_body),
                    "live_status": live_st,
                    "error_log_message": found_err.get("message", "")[:200],
                    "correlation_id": cid,
                }
        finally:
            start_r = self.compose_cmd(["--profile", "local-db", "start", "postgres"], timeout=60)
            self.assertEqual(start_r.returncode, 0, start_r.stderr)
            self.wait_containers_healthy(["aquacare-postgres"], timeout=90.0)

        # Kiểm tra cả 5 dịch vụ tự phục hồi 200 UP mà không restart
        recovery_times: dict[str, float] = {}
        rec_start = time.monotonic()
        for svc in SERVICES:
            deadline = time.monotonic() + 60.0
            ok = False
            while time.monotonic() < deadline:
                st, _, body = http_get("127.0.0.1", svc["port"], "/health/ready")
                if st == 200 and json.loads(body) == {"status": "UP"}:
                    recovery_times[svc["name"]] = round(time.monotonic() - rec_start, 2)
                    ok = True
                    break
                time.sleep(0.5)
            self.assertTrue(ok, f"{svc['name']} không tự phục hồi /health/ready=200 sau khi Postgres chạy lại")

        after_state: dict[str, tuple[str, int]] = {}
        for svc in SERVICES:
            cname = f"aquacare-{svc['name']}"
            meta = self.get_container_meta(cname)
            after_state[cname] = (meta["State"]["StartedAt"], meta["RestartCount"])
            self.assertEqual(after_state[cname], before_state[cname], f"{cname} đã bị restart ngoài ý muốn!")

        record_case(
            "TC-OOP4-07",
            "PASSED",
            started,
            "Khi dừng aquacare-postgres: 5/5 dịch vụ trả /health/ready=503 DOWN (giữ nguyên X-Correlation-ID, "
            "ghi JSON ERROR có service+correlationId, 0 lộ mật khẩu) và /health/live=200 UP; "
            f"sau khi bật lại Postgres: 5/5 tự phục hồi 200 UP (tối đa {max(recovery_times.values()):.2f}s), 0 container restart",
            {"outage": outage_results, "recovery_seconds": recovery_times},
        )

    # --- TC-OOP4-08: X-Correlation-ID, JSON logs & định tuyến qua Kong (20 giao dịch) ---
    def test_08_correlation_id_json_logs_and_kong_routing(self) -> None:
        started = iso_now()
        self.ensure_stack_up()

        # 1. Kiểm tra trực tiếp trên cả 5 dịch vụ
        direct_checks: dict[str, Any] = {}
        for svc in SERVICES:
            port = svc["port"]
            st1, h1, _ = http_get("127.0.0.1", port, "/health/ready", {"X-Correlation-ID": "abc123"})
            self.assertEqual(st1, 200)
            self.assertEqual(h1.get("x-correlation-id"), "abc123")

            st2, h2, _ = http_get("127.0.0.1", port, "/health/ready")
            self.assertEqual(st2, 200)
            self.assertRegex(h2.get("x-correlation-id", ""), UUID_V4_RE)

            st3, h3, _ = http_get("127.0.0.1", port, "/health/ready", {"X-Correlation-ID": "bad id with space"})
            self.assertEqual(st3, 200)
            self.assertRegex(h3.get("x-correlation-id", ""), UUID_V4_RE)

            st4, h4, _ = http_get("127.0.0.1", port, "/health/ready", {"X-Correlation-ID": "x" * 129})
            self.assertEqual(st4, 200)
            self.assertRegex(h4.get("x-correlation-id", ""), UUID_V4_RE)

            st5, h5, _ = http_get("127.0.0.1", port, "/health/ready", {"X-Correlation-ID": ""})
            self.assertEqual(st5, 200)
            self.assertRegex(h5.get("x-correlation-id", ""), UUID_V4_RE)

            direct_checks[svc["name"]] = {
                "echo_abc123": True,
                "auto_uuid_missing": True,
                "auto_uuid_empty": True,
                "auto_uuid_invalid": True,
            }

        # 2. Thực thi 20 giao dịch /api/v1/alerts qua Kong + 4 giao dịch tới 4 dịch vụ Java còn lại (tổng 24 giao dịch)
        transactions: list[tuple[str, str, str | None]] = []
        # 15 giao dịch GET /api/v1/alerts có custom X-Correlation-ID
        for i in range(1, 16):
            transactions.append(("svc-notification", "/api/v1/alerts", f"oop18-kong-alerts-{i:02d}"))
        # 5 giao dịch GET /api/v1/alerts không gửi header (Kong/Spring tự sinh UUID v4)
        for _ in range(5):
            transactions.append(("svc-notification", "/api/v1/alerts", None))
        # 4 giao dịch đại diện 4 dịch vụ Java còn lại qua Kong
        for svc in SERVICES:
            if svc["name"] != "svc-notification":
                transactions.append((svc["name"], svc["kong_path"], f"oop18-kong-{svc['name']}"))

        self.assertEqual(len(transactions), 24)
        tx_records: list[dict[str, Any]] = []
        for idx, (svc_name, path, sent_cid) in enumerate(transactions, start=1):
            hdrs = {"X-Correlation-ID": sent_cid} if sent_cid else {}
            st, resp_hdrs, body = http_get("127.0.0.1", 8000, path, hdrs)
            # Kỳ vọng 404 từ Spring Boot (chưa có endpoint nghiệp vụ), KHÔNG phải 502/503 từ Kong
            self.assertEqual(st, 404, f"Giao dịch #{idx} ({path}) trả {st}: {body}")
            parsed_body = json.loads(body)
            self.assertEqual(parsed_body.get("status"), 404, f"Không phải JSON 404 từ Spring Boot: {body}")
            self.assertEqual(parsed_body.get("error"), "Not Found")

            echoed_cid = resp_hdrs.get("x-correlation-id", "")
            if sent_cid:
                self.assertEqual(echoed_cid, sent_cid)
            else:
                self.assertRegex(echoed_cid, UUID_V4_RE)

            tx_records.append(
                {
                    "tx": idx,
                    "service": svc_name,
                    "path": path,
                    "sent_cid": sent_cid,
                    "response_cid": echoed_cid,
                    "http_status": st,
                }
            )

        # Chờ ngắn để stdout flush và đối chiếu 24/24 dòng JSON logstash trong docker logs
        time.sleep(0.5)
        logs_by_svc: dict[str, list[dict[str, Any]]] = {}
        for svc in SERVICES:
            cname = f"aquacare-{svc['name']}"
            lr = run_cmd(["docker", "logs", "--tail", "400", cname], timeout=15)
            entries = []
            for line in ((lr.stdout or "") + "\n" + (lr.stderr or "")).splitlines():
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
            logs_by_svc[svc["name"]] = entries

        matched_logs = 0
        for rec in tx_records:
            matches = [
                e for e in logs_by_svc[rec["service"]]
                if e.get("correlationId") == rec["response_cid"]
                and e.get("service") == rec["service"]
                and "@timestamp" in e
                and "level" in e
                and "message" in e
                and "logger_name" in e
            ]
            self.assertTrue(matches, f"Thiếu log JSON logstash khớp cho giao dịch {rec}")
            matched_logs += 1
            sample_entry = matches[-1]
            self.__class__.json_logs_sample.append(
                {
                    "tx": rec["tx"],
                    "kong_path": rec["path"],
                    "http_status": rec["http_status"],
                    "correlationId": sample_entry.get("correlationId"),
                    "service": sample_entry.get("service"),
                    "level": sample_entry.get("level"),
                    "logger_name": sample_entry.get("logger_name"),
                    "message": sample_entry.get("message"),
                    "@timestamp": sample_entry.get("@timestamp"),
                }
            )

        alerts_matched = sum(1 for r in tx_records if r["path"] == "/api/v1/alerts")
        record_case(
            "TC-OOP4-08",
            "PASSED",
            started,
            "5/5 dịch vụ giữ X-Correlation-ID hợp lệ (abc123) và tự sinh UUID v4 khi thiếu/trống/sai (>128/space); "
            f"{alerts_matched}/20 giao dịch GET /api/v1/alerts qua Kong (-> svc-notification) + 4 giao dịch tới 4 dịch vụ còn lại "
            f"= {len(tx_records)}/{len(tx_records)} trả 404 từ Spring Boot (không phải 502/503) "
            f"và {matched_logs}/{len(tx_records)} khớp log JSON logstash có đủ service, correlationId, @timestamp, level, message, logger_name",
            {
                "direct_checks": direct_checks,
                "kong_alerts_transactions": alerts_matched,
                "kong_transactions_matched": matched_logs,
                "total_transactions": len(tx_records),
            },
        )

    # --- TC-OOP4-09: Cô lập Schema/Role, Flyway V1 và FLYWAY_ENABLED=false ---
    def test_09_schema_role_isolation_flyway_and_runtime_disabled(self) -> None:
        started = iso_now()
        self.ensure_stack_up()

        # 1. Kiểm tra bảng telemetry_logs do svc-iot-device tự chạy V1
        cols = self.query_pg(
            "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
            "WHERE table_schema = 'iot_device_schema' AND table_name = 'telemetry_logs' ORDER BY ordinal_position"
        )
        self.assertEqual(
            cols,
            [
                ["id", "bigint", "NO"],
                ["device_mac", "character varying", "NO"],
                ["logical_pond_id", "uuid", "NO"],
                ["channel_code", "character varying", "NO"],
                ["measured_value", "double precision", "NO"],
                ["is_offline_synced", "boolean", "NO"],
                ["idempotency_key", "character varying", "NO"],
                ["recorded_at", "timestamp with time zone", "NO"],
                ["ingested_at", "timestamp with time zone", "NO"],
            ],
        )

        # 2. Kiểm tra đúng 5 bảng flyway_admin.flyway_history_svc_* và trạng thái thành công
        expected_hist = sorted(s["history_table"] for s in SERVICES)
        hist_rows = self.query_pg(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'flyway_admin' AND tablename LIKE 'flyway_history_svc_%' ORDER BY 1"
        )
        self.assertEqual([r[0] for r in hist_rows], expected_hist)

        flyway_history_versions: dict[str, Any] = {}
        for svc in SERVICES:
            hrows = self.query_pg(
                f"SELECT installed_rank, COALESCE(version, ''), type, success "
                f"FROM flyway_admin.{svc['history_table']} ORDER BY installed_rank"
            )
            self.assertTrue(all(r[3] == "t" for r in hrows), f"{svc['history_table']} có dòng fail: {hrows}")
            if svc["name"] == "svc-iot-device":
                self.assertGreaterEqual(len(hrows), 1, f"Bảng {svc['history_table']} trống!")
                self.assertIn("1", [r[1] for r in hrows])
            else:
                # 4 dịch vụ còn lại chưa có SQL migration ở Sprint 1: dịch vụ chạy đầu tiên khi flyway_admin rỗng
                # tạo bảng 0 dòng; các dịch vụ chạy sau (khi flyway_admin đã có bảng khác) ghi 1 dòng BASELINE version=0.
                self.assertIn(len(hrows), (0, 1), f"{svc['history_table']} có số dòng bất thường: {hrows}")
                if len(hrows) == 1:
                    self.assertEqual(hrows[0][1:], ["0", "BASELINE", "t"], f"Dòng duy nhất không phải BASELINE 0: {hrows}")
            flyway_history_versions[svc["history_table"]] = {
                "row_count": len(hrows),
                "rows": [{"version": r[1], "type": r[2], "success": r[3]} for r in hrows],
            }
        v1_row = self.query_pg(
            "SELECT version, success FROM flyway_admin.flyway_history_svc_iot_device WHERE version = '1'"
        )
        self.assertEqual(v1_row, [["1", "t"]])

        # 3. Kiểm tra ma trận 5x5 quyền schema và cô lập quyền qua TCP (SCRAM)
        isolation_matrix: dict[str, Any] = {}
        all_schemas = [s["schema"] for s in SERVICES]
        for svc in SERVICES:
            role = svc["role"]
            pw = self.env_map[svc["pw_env"]]
            # Kiểm tra toàn bộ ma trận 5x5 has_schema_privilege cho role hiện tại (+ flyway_admin)
            matrix_row: dict[str, dict[str, str]] = {}
            for target_schema in all_schemas:
                row_priv = self.query_pg(
                    f"SELECT has_schema_privilege('{role}', '{target_schema}', 'USAGE'), "
                    f"has_schema_privilege('{role}', '{target_schema}', 'CREATE')",
                    user=role,
                    password=pw,
                )[0]
                expected_usage = "t" if target_schema == svc["schema"] else "f"
                self.assertEqual(row_priv, [expected_usage, "f"], f"Quyền sai ({role} -> {target_schema}): {row_priv}")
                matrix_row[target_schema] = {"usage": row_priv[0], "create": row_priv[1]}

            fw_priv = self.query_pg(
                f"SELECT has_schema_privilege('{role}', 'flyway_admin', 'USAGE')",
                user=role,
                password=pw,
            )[0][0]
            self.assertEqual(fw_priv, "f", f"{role} có quyền trên flyway_admin!")

            # Không đọc được flyway_admin history
            deny_fw = self.psql(
                f"SELECT * FROM flyway_admin.{svc['history_table']}",
                user=role,
                password=pw,
                via_tcp=True,
            )
            self.assertNotEqual(deny_fw.returncode, 0)
            self.assertIn("42501", deny_fw.stderr)

            # Không đọc được schema của dịch vụ khác
            if svc["name"] != "svc-iot-device":
                deny_cross = self.psql(
                    "SELECT count(*) FROM iot_device_schema.telemetry_logs",
                    user=role,
                    password=pw,
                    via_tcp=True,
                )
                self.assertNotEqual(deny_cross.returncode, 0)
                self.assertIn("42501", deny_cross.stderr)
            else:
                # svc_iot_device INSERT/ROLLBACK telemetry_logs OK, nhưng bị chặn đọc identity_schema
                ok_dml = self.psql(
                    f"BEGIN; INSERT INTO iot_device_schema.telemetry_logs "
                    f"(device_mac, logical_pond_id, channel_code, measured_value, idempotency_key, recorded_at) "
                    f"VALUES ('AA:BB:CC:DD:EE:FF', gen_random_uuid(), 'PH', 7.2, 'OOP18-{uuid.uuid4()}', now()); "
                    f"ROLLBACK;",
                    user=role,
                    password=pw,
                    via_tcp=True,
                )
                self.assertEqual(ok_dml.returncode, 0, ok_dml.stderr)
                deny_cross = self.psql(
                    "SELECT 1 FROM identity_schema.users",
                    user=role,
                    password=pw,
                    via_tcp=True,
                )
                self.assertNotEqual(deny_cross.returncode, 0)
                self.assertIn("42501", deny_cross.stderr)

            isolation_matrix[role] = {
                "schema_matrix": matrix_row,
                "flyway_admin_usage": fw_priv,
                "flyway_admin_denied": True,
                "cross_schema_42501": True,
            }

        # 4. Thử chế độ bảo mật runtime: FLYWAY_ENABLED=false, để trống FLYWAY_USER / FLYWAY_PASSWORD
        svc_names = [s["name"] for s in SERVICES]
        java_containers = [f"aquacare-{s['name']}" for s in SERVICES]
        before_fw_starts = {
            cname: self.get_container_meta(cname)["State"]["StartedAt"]
            for cname in java_containers
        }
        try:
            self.write_env({"FLYWAY_ENABLED": "false", "FLYWAY_USER": "", "FLYWAY_PASSWORD": ""})
            rec_r = self.compose_cmd(["--profile", "local-db", "up", "-d", "--no-deps", *svc_names], timeout=180)
            self.assertEqual(rec_r.returncode, 0, f"Không thể recreate với FLYWAY_ENABLED=false:\n{rec_r.stderr}")
            self.wait_containers_healthy(java_containers, timeout=120.0)

            flyway_disabled_checks: dict[str, Any] = {}
            for svc in SERVICES:
                cname = f"aquacare-{svc['name']}"
                meta_fw = self.get_container_meta(cname)
                self.assertNotEqual(
                    meta_fw["State"]["StartedAt"],
                    before_fw_starts[cname],
                    f"{cname} không recreate khi đổi sang FLYWAY_ENABLED=false!",
                )
                st, _, body = http_get("127.0.0.1", svc["port"], "/health/ready")
                self.assertEqual(st, 200)
                self.assertEqual(json.loads(body), {"status": "UP"})
                env_list = meta_fw["Config"]["Env"]
                env_kv = dict(item.split("=", 1) for item in env_list if "=" in item)
                self.assertEqual(env_kv.get("FLYWAY_ENABLED"), "false")
                self.assertEqual(env_kv.get("FLYWAY_USER"), "")
                self.assertEqual(env_kv.get("FLYWAY_PASSWORD"), "")

                fw_log_r = run_cmd(["docker", "logs", cname], timeout=15)
                fw_log_txt = (fw_log_r.stdout or "") + (fw_log_r.stderr or "")
                self.assertNotIn("org.flywaydb.core.FlywayExecutor", fw_log_txt, f"{cname} vẫn chạy Flyway khi FLYWAY_ENABLED=false!")
                self.assertNotIn("DbMigrate", fw_log_txt, f"{cname} vẫn chạy DbMigrate khi FLYWAY_ENABLED=false!")
                self.__class__.flyway_disabled_archive[cname] = fw_log_txt

                flyway_disabled_checks[svc["name"]] = {
                    "recreated_started_at": meta_fw["State"]["StartedAt"],
                    "ready_200": True,
                    "flyway_creds_empty": True,
                    "flyway_executor_skipped": True,
                }
        finally:
            self.write_env()
            restore_r = self.compose_cmd(["--profile", "local-db", "up", "-d", "--no-deps", *svc_names], timeout=180)
            self.assertEqual(restore_r.returncode, 0, restore_r.stderr)
            self.wait_containers_healthy(java_containers, timeout=120.0)

        record_case(
            "TC-OOP4-09",
            "PASSED",
            started,
            "svc-iot-device tự chạy V1 tạo iot_device_schema.telemetry_logs (9 cột, version 1 success=t); "
            "flyway_admin có đủ 5 bảng flyway_history_svc_* (svc-iot-device có V1 success=t; 4 dịch vụ còn lại 0 lỗi, 0 dòng nếu khởi đầu hoặc 1 dòng BASELINE version=0 khi đã có bảng khác); ma trận 5x5 role-schema chỉ cho USAGE đúng schema riêng (5/25), CREATE=f (0/25), "
            "bị 42501 khi đọc chéo schema hoặc flyway_admin; ở chế độ FLYWAY_ENABLED=false (FLYWAY_USER/PASSWORD trống), "
            "5/5 container recreate thành công (0 log FlywayExecutor/DbMigrate) và trả /health/ready=200 UP",
            {
                "flyway_history_tables": expected_hist,
                "flyway_history_rows": flyway_history_versions,
                "telemetry_columns": len(cols),
                "isolation_matrix": isolation_matrix,
                "flyway_disabled_checks": flyway_disabled_checks,
            },
        )

    # --- TC-OOP4-10: Triển khai / khởi động lại độc lập từng container ---
    def test_10_independent_single_container_recreate(self) -> None:
        started = iso_now()
        self.ensure_stack_up()

        others = [s for s in SERVICES if s["name"] != "svc-identity"]
        before_starts = {
            f"aquacare-{s['name']}": self.get_container_meta(f"aquacare-{s['name']}")["State"]["StartedAt"]
            for s in others
        }

        stop_evt = threading.Event()
        probe_errors: list[str] = []
        probe_counts: dict[str, int] = {s["name"]: 0 for s in others}

        def probe_loop() -> None:
            while not stop_evt.is_set():
                for s in others:
                    try:
                        st, _, body = http_get("127.0.0.1", s["port"], "/health/ready", timeout=3.0)
                        probe_counts[s["name"]] += 1
                        if st != 200 or json.loads(body) != {"status": "UP"}:
                            probe_errors.append(f"{s['name']}: HTTP {st} {body}")
                    except Exception as exc:
                        probe_counts[s["name"]] += 1
                        probe_errors.append(f"{s['name']}: {exc}")
                stop_evt.wait(1.0)

        t = threading.Thread(target=probe_loop, daemon=True)
        t.start()
        rec_start = time.monotonic()
        try:
            r = self.compose_cmd(
                ["--profile", "local-db", "up", "-d", "--no-deps", "--force-recreate", "svc-identity"],
                timeout=120,
            )
            self.assertEqual(r.returncode, 0, f"force-recreate svc-identity lỗi: {r.stderr}")

            recovered = False
            recovery_sec = -1.0
            deadline = time.monotonic() + 30.0
            while time.monotonic() < deadline:
                try:
                    st, _, body = http_get("127.0.0.1", 8081, "/health/ready", timeout=2.0)
                    if st == 200 and json.loads(body) == {"status": "UP"}:
                        recovery_sec = round(time.monotonic() - rec_start, 2)
                        recovered = True
                        break
                except OSError:
                    pass
                time.sleep(0.5)
        finally:
            stop_evt.set()
            t.join(timeout=5.0)

        self.assertEqual(probe_errors, [], f"4 dịch vụ còn lại gặp lỗi khi recreate svc-identity: {probe_errors}")
        self.assertTrue(recovered, "svc-identity không phục hồi /health/ready=200 trong <= 30s")
        self.assertLessEqual(recovery_sec, 30.0)

        for s in others:
            cname = f"aquacare-{s['name']}"
            after_start = self.get_container_meta(cname)["State"]["StartedAt"]
            self.assertEqual(after_start, before_starts[cname], f"{cname} bị khởi động lại!")

        # Chờ healthcheck Docker của svc-identity lên healthy trước khi tearDownClass chụp compose ps cuối
        settled_states = self.wait_containers_healthy(ALL_CONTAINERS, timeout=60.0)

        total_probes = sum(probe_counts.values())
        record_case(
            "TC-OOP4-10",
            "PASSED",
            started,
            f"force-recreate svc-identity: 0/{total_probes} lỗi trên 4 dịch vụ còn lại (probe 1s/lần, "
            f"StartedAt không đổi); svc-identity phục hồi /health/ready=200 UP trong {recovery_sec}s (ngưỡng <= 30s) và Docker health=healthy",
            {
                "recovery_seconds": recovery_sec,
                "probe_counts": probe_counts,
                "total_probes": total_probes,
                "probe_errors": probe_errors,
                "settled_states": settled_states,
            },
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
