"""Runner tổng hợp thực thi và xuất hồ sơ bằng chứng cho kiểm chứng OOP-4 (Task Jira OOP-18).

Chỉ dùng thư viện chuẩn Python 3.10+. Ví dụ:
    python tests/sprint-1/oop-18/run_oop04_verification.py \
        --source /path/to/aquacare-oosd \
        --sha 9a9bc347982384e206ab3200fc2aa97513c567d02a24add2079ca4ea2bbe714b \
        --branch sprint-1 \
        --evidence docs/testing/sprint-1/oop-18/RUN-20261218-01 \
        --run-id RUN-20261218-01 \
        --tester "Trần Hồng Sơn" \
        --environment LOCAL
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_oop4_java_services as suite_mod  # noqa: E402

CSV_HEADERS = [
    "Execution_ID",
    "Test_Run_ID",
    "Sprint",
    "Build_Commit",
    "Environment",
    "Platform",
    "Requirement_IDs",
    "Test_Case_ID",
    "Test_Case_Version",
    "Test_Case_Title",
    "Test_Level",
    "Test_Type",
    "Execution_Mode",
    "Priority",
    "Preconditions",
    "Test_Data",
    "Test_Steps",
    "Expected_Result",
    "Actual_Result",
    "Status",
    "Evidence_URLs",
    "Tester",
    "Started_At",
    "Finished_At",
    "Duration_Seconds",
    "Review_Status",
    "Notes",
]

PROVENANCE_FILES = [
    "docker-compose.yml",
    ".env.example",
    ".gitignore",
    "services/pom.xml",
    "services/docker-compose.java.yml",
    "services/checkstyle/google_checks.xml",
    "services/svc-common/pom.xml",
    "services/svc-common/src/main/resources/application-common.yml",
    "services/svc-common/src/main/java/com/aquacare/common/web/CorrelationIdFilter.java",
    "services/svc-common/src/main/java/com/aquacare/common/web/CorrelationIdContext.java",
    "services/svc-common/src/main/java/com/aquacare/common/health/DatabaseReadinessHealthIndicator.java",
    "services/svc-common/src/main/java/com/aquacare/common/config/FlywayEnvEnvironmentPostProcessor.java",
    "services/svc-common/src/main/java/com/aquacare/common/config/AquaCareCommonAutoConfiguration.java",
    "services/svc-identity/Dockerfile",
    "services/svc-identity/pom.xml",
    "services/svc-identity/src/main/resources/application.yml",
    "services/svc-pond-config/Dockerfile",
    "services/svc-pond-config/pom.xml",
    "services/svc-pond-config/src/main/resources/application.yml",
    "services/svc-iot-device/Dockerfile",
    "services/svc-iot-device/pom.xml",
    "services/svc-iot-device/src/main/resources/application.yml",
    "services/svc-iot-device/src/main/resources/db/migration/V1__create_telemetry_logs.sql",
    "services/svc-commerce-ops/Dockerfile",
    "services/svc-commerce-ops/pom.xml",
    "services/svc-commerce-ops/src/main/resources/application.yml",
    "services/svc-notification/Dockerfile",
    "services/svc-notification/pom.xml",
    "services/svc-notification/src/main/resources/application.yml",
]

CASE_ORDER: list[dict[str, str]] = [
    {
        "id": "TC-OOP4-01",
        "method": "test_01_maven_build_checkstyle_and_no_tests_in_oosd",
        "title": "Build Maven multi-module, Checkstyle Google Java Style và thử âm tính",
        "reqs": "NFR-MAINT-002;CON-TECH-001",
        "level": "SYSTEM",
        "type": "MAINTAINABILITY;FUNCTIONAL",
        "priority": "P1",
        "data": "Bản sao tạm services/ (6 module); thử âm tính chèn import java.util.* vào IdentityApplication.java",
        "expected": "mvn -q package exit=0; checkstyle:check từ cả 6 module con exit=0 (0 violations); thử âm tính fail ở pha validate; aquacare-oosd chứa 0 file test",
        "srs_ref": "TC-NFR-15",
    },
    {
        "id": "TC-OOP4-02",
        "method": "test_02_service_structure_and_layer_packages",
        "title": "Cấu trúc 5 dịch vụ Java và phân tầng package theo SRS Phụ lục B.5.2",
        "reqs": "CON-TECH-001;CON-MICRO-001",
        "level": "INTEGRATION",
        "type": "MAINTAINABILITY;FUNCTIONAL",
        "priority": "P1",
        "data": "5 module svc-identity/pond-config/iot-device/commerce-ops/notification (pom.xml, application.yml, src/main/java/...)",
        "expected": "Đủ 5 module đúng port/schema/role/flyway_history_svc_*, đủ 4 package domain/application/infrastructure/api, 0 endpoint nghiệp vụ và 0 Spring Security",
        "srs_ref": "SRS B.5.2",
    },
    {
        "id": "TC-OOP4-03A",
        "method": "test_03a_junit_correlation_id_filter",
        "title": "Unit test JUnit 5: CorrelationIdFilter & CorrelationIdContext",
        "reqs": "NFR-MAINT-002;NFR-MAINT-003",
        "level": "UNIT",
        "type": "FUNCTIONAL;SECURITY",
        "priority": "P1",
        "data": "services/svc-common/src/test/java/com/aquacare/common/web/CorrelationIdFilterTest.java",
        "expected": "Giữ header 1..128 ASCII in được; sinh UUID v4 khi thiếu/trống/>128/không hợp lệ/CRLF; giữ correlationId qua ERROR dispatch; log status 500 khi exception không bắt; xóa MDC",
        "srs_ref": "TC-MICRO-04",
    },
    {
        "id": "TC-OOP4-03B",
        "method": "test_03b_junit_db_readiness_health_indicator",
        "title": "Unit test JUnit 5: DatabaseReadinessHealthIndicator",
        "reqs": "NFR-MAINT-002;NFR-MAINT-003;NFR-SEC-001",
        "level": "UNIT",
        "type": "FUNCTIONAL;SECURITY",
        "priority": "P1",
        "data": "services/svc-common/src/test/java/com/aquacare/common/health/DatabaseReadinessHealthIndicatorTest.java",
        "expected": "Trả UP khi SELECT 1 hợp lệ (timeout 2s), DOWN khi rỗng hoặc lỗi; che password=*** và ://***:***@ trong log ERROR",
        "srs_ref": "TC-MICRO-03",
    },
    {
        "id": "TC-OOP4-03C",
        "method": "test_03c_junit_flyway_env_post_processor",
        "title": "Unit test JUnit 5: FlywayEnvEnvironmentPostProcessor",
        "reqs": "NFR-MAINT-002;SW-002",
        "level": "UNIT",
        "type": "FUNCTIONAL",
        "priority": "P1",
        "data": "services/svc-common/src/test/java/com/aquacare/common/config/FlywayEnvEnvironmentPostProcessorTest.java",
        "expected": "Ánh xạ FLYWAY_URL/USER/PASSWORD đúng quy tắc trim, không ghi đè spring.flyway.* ưu tiên cao hơn, chèn sau systemEnvironment, bỏ qua giá trị rỗng",
        "srs_ref": "SW-002",
    },
    {
        "id": "TC-OOP4-04",
        "method": "test_04_docker_multi_stage_and_hardening",
        "title": "Docker build multi-stage và hardening 5 container Java",
        "reqs": "NFR-MAINT-003;NFR-SEC-003",
        "level": "SYSTEM",
        "type": "SECURITY;MAINTAINABILITY",
        "priority": "P1",
        "data": "5 Dockerfile (context ./services) và docker inspect/exec trên 5 container đang chạy",
        "expected": "5 image build thành công (JRE-only không chứa mvn); uid=10001(aquacare), no-new-privileges:true, /app/app.jar root:root 0444 không ghi đè được, PID 1 có -Xmx256m và -XX:+ExitOnOutOfMemoryError, cổng host chỉ bind 127.0.0.1",
        "srs_ref": "NFR-MAINT-003",
    },
    {
        "id": "TC-OOP4-05",
        "method": "test_05_env_fail_fast_and_clean_compose_startup",
        "title": "Fail-fast biến môi trường bắt buộc và khởi chạy Compose sạch 9/9 container",
        "reqs": "SW-002;NFR-MAINT-003;NFR-SEC-001",
        "level": "SYSTEM",
        "type": "RELIABILITY;SECURITY",
        "priority": "P1",
        "data": "Thư mục cô lập thiếu .env; .env bỏ trống từng biến bắt buộc (DB_HOST, POSTGRES_PASSWORD, DB_PASSWORD_*, RABBITMQ_*, MQTT_*); .env giả lập sinh ngẫu nhiên",
        "expected": "docker compose --profile local-db config exit!=0 và nêu rõ biến thiếu; up -d --build đưa đủ 9/9 container đạt (healthy); 0 lộ mật khẩu trong logs; 0 file bí mật trong Git",
        "srs_ref": "TC-MICRO-03",
    },
    {
        "id": "TC-OOP4-06",
        "method": "test_06_health_probes_and_endpoint_restrictions",
        "title": "Actuator Health Probes (/health/live, /health/ready) và khóa endpoint nội bộ",
        "reqs": "NFR-MAINT-003;NFR-SEC-003",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;SECURITY",
        "priority": "P1",
        "data": "5 dịch vụ cổng 8081/8082/8083/8086/8087; endpoint /health/live, /health/ready, /health, /env, /beans, /actuator, /actuator/health, /health/metrics, /metrics, /info",
        "expected": "/health/live, /health/ready trả 200 {\"status\":\"UP\"} (show-details: never); /health giữ show-details: never; các endpoint không mở trả 404",
        "srs_ref": "TC-MICRO-03",
    },
    {
        "id": "TC-OOP4-07",
        "method": "test_07_db_outage_and_auto_recovery_without_restart",
        "title": "Mất kết nối CSDL (503 DOWN) và tự phục hồi không cần restart",
        "reqs": "NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "RELIABILITY;MAINTAINABILITY",
        "priority": "P1",
        "data": "docker compose --profile local-db stop/start postgres; header X-Correlation-ID: oop18-db-down-<svc>",
        "expected": "Khi DB dừng: 5/5 /health/ready trả 503 DOWN (echo X-Correlation-ID, log JSON ERROR không lộ mật khẩu), /health/live vẫn 200 UP; bật lại DB: 5/5 tự phục hồi 200 UP, StartedAt/RestartCount không đổi",
        "srs_ref": "TC-MICRO-03",
    },
    {
        "id": "TC-OOP4-08",
        "method": "test_08_correlation_id_json_logs_and_kong_routing",
        "title": "Truy vết X-Correlation-ID, JSON logs (logstash) và định tuyến qua Kong",
        "reqs": "NFR-MAINT-003;CON-MICRO-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;MAINTAINABILITY",
        "priority": "P1",
        "data": "abc123 / thiếu / rỗng / sai trên 5 dịch vụ + 20 giao dịch GET /api/v1/alerts và 4 giao dịch các dịch vụ khác qua Kong http://127.0.0.1:8000",
        "expected": "Echo đúng abc123, sinh UUID v4 khi thiếu/rỗng/sai; 20/20 /api/v1/alerts (+ 4 dịch vụ khác = 24/24) qua Kong trả 404 từ Spring Boot (không phải 502/503) và khớp log JSON logstash có service + correlationId",
        "srs_ref": "TC-MICRO-04",
    },
    {
        "id": "TC-OOP4-09",
        "method": "test_09_schema_role_isolation_flyway_and_runtime_disabled",
        "title": "Cô lập Schema/Role, Flyway tích hợp OOP-3 và chế độ FLYWAY_ENABLED=false",
        "reqs": "SW-002;CON-MICRO-001;NFR-SEC-002",
        "level": "INTEGRATION",
        "type": "SECURITY;FUNCTIONAL",
        "priority": "P1",
        "data": "PostgreSQL bridge TCP (SCRAM) với 5 role svc_* (ma trận 5x5); override FLYWAY_ENABLED=false và FLYWAY_USER/PASSWORD rỗng",
        "expected": "iot_device_schema.telemetry_logs (9 cột, V1 success=t); đủ 5 bảng flyway_admin.flyway_history_svc_* (V1 success=t ở svc-iot-device, 0 dòng fail); ma trận 5x5 chỉ USAGE schema riêng (CREATE=f), 42501 khi đọc chéo hoặc flyway_admin; FLYWAY_ENABLED=false vẫn đạt 200 UP và 0 log FlywayExecutor",
        "srs_ref": "TC-NFR-06",
    },
    {
        "id": "TC-OOP4-10",
        "method": "test_10_independent_single_container_recreate",
        "title": "Triển khai / khởi động lại độc lập container svc-identity",
        "reqs": "NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "RELIABILITY;MAINTAINABILITY",
        "priority": "P1",
        "data": "docker compose --profile local-db up -d --no-deps --force-recreate svc-identity; probe /health/ready 4 dịch vụ còn lại mỗi 1s",
        "expected": "0 lỗi ở 4 dịch vụ còn lại (StartedAt không đổi); svc-identity phục hồi 200 UP trong <= 30s",
        "srs_ref": "TC-MICRO-03",
    },
]


CASE_EVIDENCE_FILES: dict[str, list[str]] = {
    "TC-OOP4-01": ["unittest.log", "maven-build.log", "checkstyle-negative.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-02": ["unittest.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-03A": ["unittest.log", "junit-svc-common.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-03B": ["unittest.log", "junit-svc-common.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-03C": ["unittest.log", "junit-svc-common.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-04": ["unittest.log", "compose-build.log", "inspect-snapshots.json", "containers.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-05": ["unittest.log", "compose-build.log", "containers.log", "inspect-snapshots.json", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-06": ["unittest.log", "containers.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-07": ["unittest.log", "containers.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-08": ["unittest.log", "json-logs-sample.jsonl", "containers.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-09": ["unittest.log", "containers.log", "results.json", "environment.json", "provenance.json"],
    "TC-OOP4-10": ["unittest.log", "containers.log", "inspect-snapshots.json", "results.json", "environment.json", "provenance.json"],
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_environment() -> dict[str, Any]:
    selinux = "N/A (Windows)"
    if platform.system() != "Windows" and shutil.which("getenforce"):
        res = subprocess.run(["getenforce"], capture_output=True, text=True, check=False)
        if res.returncode == 0:
            selinux = res.stdout.strip()
    docker_info = suite_mod.detect_docker_stack()
    host_java = "unavailable"
    if shutil.which("java"):
        jr = suite_mod.run_cmd(["java", "-version"], timeout=10)
        host_java = (jr.stdout + jr.stderr).strip().splitlines()[0] if (jr.stdout + jr.stderr).strip() else "unknown"
    return {
        "os": f"{platform.system()} {platform.release()} ({platform.version()}, {platform.machine()})",
        "selinux": selinux,
        "docker_client_version": docker_info["docker_client_version"],
        "docker_server_version": docker_info["docker_server_version"],
        "compose_version": docker_info["compose_version"],
        "python": platform.python_version(),
        "host_java": host_java,
        "host_maven": "not installed (executed via Docker image " + suite_mod.MAVEN_IMAGE + ")",
        "maven_image": suite_mod.MAVEN_IMAGE,
        "runtime_base_image": "eclipse-temurin:21-jre-alpine",
    }


def format_platform(env_info: dict[str, Any]) -> str:
    return (
        f"{env_info['os']}; SELinux={env_info['selinux']}; "
        f"Docker Engine {env_info['docker_server_version']} (Client {env_info['docker_client_version']}); "
        f"{env_info['compose_version']}; Python {env_info['python']}; "
        f"Maven/JDK={env_info.get('maven_jdk', env_info['maven_image'])}"
    )


def compute_provenance(source_dir: Path, sha: str, branch: str) -> dict[str, Any]:
    files: dict[str, Any] = {}
    for rel in PROVENANCE_FILES:
        fp = source_dir / rel
        if fp.is_file():
            raw = fp.read_bytes()
            eol = "CRLF" if b"\r\n" in raw else ("LF" if b"\n" in raw else "NONE")
            lf_norm = raw.replace(b"\r\n", b"\n")
            files[rel] = {
                "sha256": sha256_file(fp),
                "lf_normalized_sha256": hashlib.sha256(lf_norm).hexdigest(),
                "bytes": len(raw),
                "line_endings": eol,
            }
        else:
            files[rel] = {"missing": True}
    repo_name = (
        "ThaiDevv/Aquacare-Test (synced from ngnsusinn/aquacare-oosd)"
        if suite_mod.is_test_repo(source_dir)
        else "ngnsusinn/aquacare-oosd"
    )
    return {
        "repository": repo_name,
        "branch": branch,
        "pr_origin": "#15 (OOP-4, merged into sprint-1)",
        "commit_sha": sha,
        "files": files,
    }


def write_csv_bom_crlf(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS, lineterminator="\r\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy kiểm chứng OOP-4 (OOP-18) và xuất hồ sơ bằng chứng.")
    parser.add_argument("--source", default=str(REPO_ROOT), help="Đường dẫn tới bản checkout aquacare-oosd (mặc định: repo hiện tại khi đã đồng bộ)")
    parser.add_argument("--sha", required=True, help="Commit SHA-256 đầy đủ (64 hex)")
    parser.add_argument("--branch", default="sprint-1")
    parser.add_argument("--evidence", required=True, help="Thư mục lưu bằng chứng RUN-*")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--tester", default="Trần Hồng Sơn")
    parser.add_argument("--environment", default="LOCAL", choices=["LOCAL", "DEV", "QA", "STAGING", "UAT", "PROD", "CI"])
    parser.add_argument("--sprint", default="Sprint 1")
    args = parser.parse_args()

    source_dir = Path(args.source).resolve()
    evidence_dir = Path(args.evidence).resolve()
    evidence_dir.mkdir(parents=True, exist_ok=True)
    run_id = args.run_id or evidence_dir.name
    date_part = datetime.now().astimezone().strftime("%Y%m%d")

    os.environ["AQUACARE_SRC"] = str(source_dir)
    suite_mod.CASE_RECORDS.clear()

    env_info = collect_environment()
    provenance = compute_provenance(source_dir, args.sha, args.branch)

    # Chạy test_05 (fail-fast .env + khởi chạy sạch) trước test_04 (hardening container đã chạy),
    # nhưng giữ CASE_ORDER theo đúng thứ tự TC-OOP4-01..10 trong CSV/báo cáo.
    run_order = [
        "test_01_maven_build_checkstyle_and_no_tests_in_oosd",
        "test_02_service_structure_and_layer_packages",
        "test_03a_junit_correlation_id_filter",
        "test_03b_junit_db_readiness_health_indicator",
        "test_03c_junit_flyway_env_post_processor",
        "test_05_env_fail_fast_and_clean_compose_startup",
        "test_04_docker_multi_stage_and_hardening",
        "test_06_health_probes_and_endpoint_restrictions",
        "test_07_db_outage_and_auto_recovery_without_restart",
        "test_08_correlation_id_json_logs_and_kong_routing",
        "test_09_schema_role_isolation_flyway_and_runtime_disabled",
        "test_10_independent_single_container_recreate",
    ]
    log_buf = io.StringIO()
    suite = unittest.TestSuite(suite_mod.TestOOP4JavaServices(m) for m in run_order)
    runner = unittest.TextTestRunner(stream=log_buf, verbosity=2)
    run_started = suite_mod.iso_now()
    unittest_result = runner.run(suite)
    run_finished = suite_mod.iso_now()

    env_info["maven_jdk"] = suite_mod.TestOOP4JavaServices.extra_versions.get("maven_jdk", env_info["maven_image"])
    env_info["crlf_normalized_in_temp_copy"] = suite_mod.TestOOP4JavaServices.extra_versions.get(
        "crlf_normalized_in_temp_copy", "none"
    )
    platform_str = format_platform(env_info)

    unittest_log_text = log_buf.getvalue()
    (evidence_dir / "unittest.log").write_text(unittest_log_text, encoding="utf-8")
    (evidence_dir / "maven-build.log").write_text(
        suite_mod.TestOOP4JavaServices.maven_build_log, encoding="utf-8"
    )
    (evidence_dir / "checkstyle-negative.log").write_text(
        suite_mod.TestOOP4JavaServices.checkstyle_negative_log, encoding="utf-8"
    )
    (evidence_dir / "junit-svc-common.log").write_text(
        suite_mod.TestOOP4JavaServices.junit_log, encoding="utf-8"
    )
    (evidence_dir / "compose-build.log").write_text(
        suite_mod.TestOOP4JavaServices.compose_build_log, encoding="utf-8"
    )

    container_logs_parts = [
        f"==================== {cname} ====================\n{txt}\n"
        for cname, txt in suite_mod.TestOOP4JavaServices.container_logs_archive.items()
    ]
    if suite_mod.TestOOP4JavaServices.flyway_disabled_archive:
        container_logs_parts.append(
            "\n==================== TC-OOP4-09: FLYWAY_ENABLED=false RUNTIME LOGS ====================\n"
        )
        for cname, txt in suite_mod.TestOOP4JavaServices.flyway_disabled_archive.items():
            container_logs_parts.append(f"--- [FLYWAY_ENABLED=false] {cname} ---\n{txt}\n")
    (evidence_dir / "containers.log").write_text("\n".join(container_logs_parts), encoding="utf-8")
    (evidence_dir / "inspect-snapshots.json").write_text(
        json.dumps(suite_mod.TestOOP4JavaServices.inspect_snapshots, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    jsonl_lines = [
        json.dumps(item, ensure_ascii=False)
        for item in suite_mod.TestOOP4JavaServices.json_logs_sample
    ]
    (evidence_dir / "json-logs-sample.jsonl").write_text(
        ("\n".join(jsonl_lines) + "\n") if jsonl_lines else "",
        encoding="utf-8",
    )

    failure_map: dict[str, tuple[str, str]] = {}
    class_level_issue: tuple[str, str] | None = None
    for test, tb in unittest_result.failures:
        m = getattr(test, "_testMethodName", None)
        if m:
            failure_map[m] = ("FAILED", tb)
        else:
            class_level_issue = ("FAILED", tb)
    for test, tb in unittest_result.errors:
        m = getattr(test, "_testMethodName", None)
        if m:
            failure_map[m] = ("FAILED", tb)
        else:
            class_level_issue = ("FAILED", tb)
    for test, reason in unittest_result.skipped:
        m = getattr(test, "_testMethodName", None)
        if m:
            failure_map[m] = ("SKIPPED", reason)
        else:
            class_level_issue = ("BLOCKED", reason)
    if class_level_issue:
        for meta in CASE_ORDER:
            failure_map.setdefault(meta["method"], class_level_issue)

    docs_testing_dir = REPO_ROOT / "docs" / "testing"
    try:
        rel_evidence = evidence_dir.relative_to(docs_testing_dir).as_posix()
    except ValueError:
        rel_evidence = evidence_dir.name

    preconditions = (
        f"Bản {args.branch} ngnsusinn/aquacare-oosd (PR #15 OOP-4 đã merge, commit {args.sha[:12]}) "
        f"trong thư mục tạm cô lập; Docker Engine {env_info['docker_server_version']} + {env_info['compose_version']}; "
        f"Maven/JDK qua {suite_mod.MAVEN_IMAGE}; Python {env_info['python']}; các cổng 8000/8443/8883/8081/8082/8083/8086/8087 trống"
    )

    csv_rows: list[dict[str, str]] = []
    results_cases: list[dict[str, Any]] = []
    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0}

    for idx, meta in enumerate(CASE_ORDER, start=1):
        cid = meta["id"]
        method = meta["method"]
        rec = suite_mod.CASE_RECORDS.get(cid)
        timing = suite_mod.TestOOP4JavaServices.case_timings.get(method)
        if method in failure_map:
            status, tb = failure_map[method]
            actual = f"{status}: {tb.strip().splitlines()[-1]}"
            started_at = (rec or timing or {}).get("started_at", run_started)
            finished_at = (rec or timing or {}).get("finished_at", run_finished)
            dur_val = (rec or timing or {}).get("duration")
            duration = str(dur_val) if dur_val is not None else ""
            details = {"traceback": tb, **(rec.get("details", {}) if rec else {})}
        elif rec:
            status = rec["status"]
            actual = rec["actual"]
            started_at = rec["started_at"]
            finished_at = rec["finished_at"]
            duration = str(rec["duration"])
            details = rec.get("details", {})
        else:
            status = "NOT_RUN"
            actual = "Không có bản ghi thực thi."
            started_at = ""
            finished_at = ""
            duration = ""
            details = {}

        counts[status] = counts.get(status, 0) + 1
        exe_id = f"EXE-OOP-18-{date_part}-{idx:04d}"
        steps = (
            f"1. python tests/sprint-1/oop-18/run_oop04_verification.py --source <checkout {args.sha[:12]}> "
            f"--sha {args.sha} --evidence docs/testing/{rel_evidence}; "
            f"2. Thực thi {method} trong tests/sprint-1/oop-18/test_oop4_java_services.py"
        )
        notes = (
            f"Jira OOP-18 / OOP-4 (label kiem-chung); tham chiếu {meta['srs_ref']}. "
            f"OS={env_info['os']}; SELinux={env_info['selinux']}; Docker={env_info['docker_server_version']}; "
            f"{env_info['compose_version']}; Maven/JDK={env_info['maven_jdk']}. "
            "Lưu ý: services/svc-common/pom.xml chưa khai báo spring-boot-starter-test nên runner chỉ thêm dependency scope=test "
            "trên bản sao tạm khi chạy JUnit 5. Không sửa mã sản phẩm và không sửa docs/testing/test-results.csv chung."
        )

        case_evidence = ";".join(
            f"{rel_evidence}/{fname}"
            for fname in CASE_EVIDENCE_FILES.get(
                cid, ["unittest.log", "results.json", "environment.json", "provenance.json"]
            )
        )

        csv_rows.append(
            {
                "Execution_ID": exe_id,
                "Test_Run_ID": run_id,
                "Sprint": args.sprint,
                "Build_Commit": args.sha,
                "Environment": args.environment,
                "Platform": platform_str,
                "Requirement_IDs": meta["reqs"],
                "Test_Case_ID": cid,
                "Test_Case_Version": "1.0",
                "Test_Case_Title": meta["title"],
                "Test_Level": meta["level"],
                "Test_Type": meta["type"],
                "Execution_Mode": "AUTOMATED",
                "Priority": meta["priority"],
                "Preconditions": preconditions,
                "Test_Data": meta["data"],
                "Test_Steps": steps,
                "Expected_Result": meta["expected"],
                "Actual_Result": actual,
                "Status": status,
                "Evidence_URLs": case_evidence,
                "Tester": args.tester,
                "Started_At": started_at,
                "Finished_At": finished_at,
                "Duration_Seconds": duration,
                "Review_Status": "",
                "Notes": notes,
            }
        )
        results_cases.append(
            {
                "execution_id": exe_id,
                "test_case_id": cid,
                "method": method,
                "title": meta["title"],
                "requirements": meta["reqs"].split(";"),
                "srs_ref": meta["srs_ref"],
                "status": status,
                "started_at": started_at,
                "finished_at": finished_at,
                "duration_seconds": float(duration) if duration else None,
                "actual_result": actual,
                "details": details,
            }
        )

    total = len(CASE_ORDER)
    concluded = counts["PASSED"] + counts["FAILED"]
    pass_rate = round((counts["PASSED"] / concluded) * 100.0, 2) if concluded else None
    conclusion_rate = round((concluded / total) * 100.0, 2) if total else 0.0

    summary = {
        "task_qa": "OOP-18",
        "task_feature": "OOP-4",
        "run": run_id,
        "branch": args.branch,
        "sha": args.sha,
        "environment": args.environment,
        "tester": args.tester,
        "started_at": run_started,
        "finished_at": run_finished,
        "total": total,
        "status": counts,
        "pass_rate": pass_rate,
        "conclusion_rate": conclusion_rate,
        "unittest": {
            "tests_run": unittest_result.testsRun,
            "failures": len(unittest_result.failures),
            "errors": len(unittest_result.errors),
            "skipped": len(unittest_result.skipped),
            "was_successful": unittest_result.wasSuccessful(),
        },
        "out_of_scope_not_failed": [
            "Nghiệp vụ và endpoint REST nghiệp vụ của từng dịch vụ Java (Sprint 2+)",
            "Spring Security / JWT / RBAC (Sprint 2)",
            "Tích hợp RabbitMQ / MQTT trong code Java (OOP-7 và Sprint 2+)",
            "Chạy trên Supabase Cloud thật (chỉ kiểm cấu hình ENV và FLYWAY_ENABLED=false cục bộ)",
            "Đo độ bao phủ nghiệp vụ >= 80%",
        ],
        "review": "",
        "completion_status": (
            "COMPLETED_CURRENT_SCOPE"
            if unittest_result.wasSuccessful() and len(unittest_result.skipped) == 0
            else "HAS_FAILURES_OR_SKIPS"
        ),
    }

    (evidence_dir / "environment.json").write_text(json.dumps(env_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "results.json").write_text(json.dumps({"run_id": run_id, "cases": results_cases}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv_bom_crlf(evidence_dir / "test-results.csv", csv_rows)

    sha_map = {
        fp.name: sha256_file(fp)
        for fp in sorted(evidence_dir.iterdir())
        if fp.is_file() and fp.name != "SHA256SUMS.json"
    }
    (evidence_dir / "SHA256SUMS.json").write_text(json.dumps(sha_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(unittest_log_text)
    print(
        f"Tổng hợp {run_id}: PASSED={counts['PASSED']}, FAILED={counts['FAILED']}, "
        f"BLOCKED={counts['BLOCKED']}, SKIPPED={counts['SKIPPED']}, "
        f"pass_rate={pass_rate}%, conclusion_rate={conclusion_rate}%"
    )
    all_ok = unittest_result.wasSuccessful() and len(unittest_result.skipped) == 0 and counts["NOT_RUN"] == 0
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
