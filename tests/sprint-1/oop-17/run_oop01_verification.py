"""Runner tổng hợp thực thi và xuất hồ sơ bằng chứng cho kiểm chứng OOP-1 (Task Jira OOP-17).

Ví dụ chạy local:
    python tests/sprint-1/oop-17/run_oop01_verification.py \
        --source /path/to/aquacare-oosd \
        --sha 287d14f9d94ae6042ce52c6d410905dc272fbeac3783766421b621e86c6071e9 \
        --evidence docs/testing/sprint-1/oop-17/RUN-20261217-01 \
        --run-id RUN-20261217-01 \
        --tester "Trần Duy Tân" \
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

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_oop1_infra as suite_mod  # noqa: E402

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
    "infra/docker-compose.yml",
    "infra/kong/kong.yml",
    "infra/rabbitmq/rabbitmq.conf",
    "infra/rabbitmq/docker-entrypoint.sh",
    "infra/rabbitmq/definitions.json",
    "infra/mosquitto/Dockerfile",
    "infra/mosquitto/mosquitto.conf",
    "infra/mosquitto/docker-entrypoint.sh",
    "infra/mosquitto/healthcheck.sh",
    "contracts/openapi.yaml",
    "contracts/asyncapi.yaml",
]

CASE_ORDER: list[dict[str, str]] = [
    {
        "id": "TC-OOP1-01",
        "method": "test_01_clean_startup_and_restart_recovery",
        "title": "Khởi chạy sạch Docker Compose và phục hồi sau restart",
        "reqs": "SW-ENV-004;NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "RELIABILITY;MAINTAINABILITY",
        "priority": "P1",
        "data": "docker-compose.yml + infra/docker-compose.yml; tệp .env sao chép từ .env.example với tài khoản/mật khẩu giả lập chỉ dùng cho kiểm thử",
        "expected": "Chạy quy trình <= 5 lệnh (cp .env.example .env && docker compose up -d): cả 3 container (aquacare-api-gateway, aquacare-event-bus, aquacare-mqtt-broker) đạt trạng thái (healthy) trong <= 120 giây; chạy docker compose restart: cả 3 container phục hồi (healthy) ổn định trong <= 120 giây",
        "srs_ref": "TC-MICRO-03",
    },
    {
        "id": "TC-OOP1-02",
        "method": "test_02_host_port_isolation_and_internal_network",
        "title": "Cô lập cổng host và mạng nội bộ aquacare-net",
        "reqs": "CON-MICRO-002;NFR-SEC-003",
        "level": "SYSTEM",
        "type": "SECURITY",
        "priority": "P1",
        "data": "docker inspect trên 3 container (aquacare-api-gateway, aquacare-event-bus, aquacare-mqtt-broker) và mạng aquacare-net; kiểm tra cổng TCP loopback 8001, 8100, 5672, 15672, 1883",
        "expected": "Kong chỉ mở 127.0.0.1:8000 (loopback) và 8443, tắt Kong Admin (KONG_ADMIN_LISTEN=off) và không expose 8001/8100; RabbitMQ không mở cổng host (5672/15672 chỉ nội bộ); Mosquitto chỉ mở 8883 (1883 chỉ nội bộ); cả 3 container cùng thuộc mạng bridge aquacare-net",
        "srs_ref": "TC-NFR-07",
    },
    {
        "id": "TC-OOP1-03",
        "method": "test_03_env_fail_fast_and_git_secret_hygiene",
        "title": "Xác thực fail-fast biến môi trường bắt buộc và kiểm tra không lộ bí mật trong Git",
        "reqs": "NFR-SEC-001;NFR-MAINT-002",
        "level": "SYSTEM",
        "type": "SECURITY;MAINTAINABILITY",
        "priority": "P1",
        "data": "Thư mục cô lập thiếu .env; .env bỏ trống và bỏ hẳn từng biến RABBITMQ_DEFAULT_USER, RABBITMQ_DEFAULT_PASS, MQTT_USERNAME, MQTT_PASSWORD; danh sách tệp git ls-files và .gitignore của repo nguồn",
        "expected": "docker compose config thất bại ngay (exit != 0) khi thiếu .env và khi bỏ trống/bỏ hẳn từng biến bắt buộc, nêu đích danh tên biến thiếu; .gitignore chặn .env và *.key; không có tệp .env hay khóa riêng *.key/*.pem trong mã nguồn OOP-1",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP1-04",
        "method": "test_04_static_openapi_kong_contract_alignment",
        "title": "Đối chiếu tĩnh 100% hợp đồng OpenAPI 3.1 (x-service) với cấu hình Kong",
        "reqs": "SW-001;CON-MICRO-002;NFR-MAINT-002",
        "level": "INTEGRATION",
        "type": "CONTRACT;MAINTAINABILITY",
        "priority": "P1",
        "data": "contracts/openapi.yaml (20 đường dẫn / 23 operation) và infra/kong/kong.yml; kênh WebSocket /ws/v1/ponds/{pondId}/live",
        "expected": "Toàn bộ 23 operation (20 đường dẫn) và /ws/v1/ponds/{pondId}/live khớp 1-1 với infra/kong/kong.yml; các route đặc thù (/ponds/{pondId}/telemetry, /relays/*, /feeding/*) có regex_priority: 200 ưu tiên hơn /ponds/* (100); toàn bộ route đặt strip_path: false; kong config parse đạt exit=0",
        "srs_ref": "TC-NFR-15",
    },
    {
        "id": "TC-OOP1-05A",
        "method": "test_05a_live_rest_routing_23_operations",
        "title": "Định tuyến thực tế 23 REST operation (HTTP 8000 và HTTPS 8443) qua Kong",
        "reqs": "SW-001;COM-004;CON-MICRO-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "7 mock upstream (svc-identity:8081 .. svc-notification:8087) trên aquacare-net; 23 operation từ contracts/openapi.yaml gửi qua cả HTTP 8000 và HTTPS 8443 (46 yêu cầu)",
        "expected": "Toàn bộ 46/46 yêu cầu trả HTTP 200 từ đúng dịch vụ và cổng đích (8081..8087) theo x-service và giữ nguyên đường dẫn đầy đủ /api/v1/...",
        "srs_ref": "TC-NFR-15",
    },
    {
        "id": "TC-OOP1-05B",
        "method": "test_05b_live_websocket_routing_ws_and_wss",
        "title": "Định tuyến thực tế WebSocket (WS 8000 và WSS 8443) qua Kong",
        "reqs": "SW-001;COM-004;CON-MICRO-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "ws://127.0.0.1:8000/ws/v1/ponds/11111111-1111-4111-8111-111111111111/live và wss://127.0.0.1:8443/ws/v1/ponds/11111111-1111-4111-8111-111111111111/live; payload auth JSON giả lập",
        "expected": "Cả WS và WSS nhận HTTP 101 Switching Protocols, Sec-WebSocket-Accept hợp lệ, echo hai chiều tới svc-iot-device:8083 và mang X-Correlation-ID đồng nhất",
        "srs_ref": "TC-NFR-15",
    },
    {
        "id": "TC-OOP1-06",
        "method": "test_06_correlation_id_and_cors_for_react_spa",
        "title": "Plugin X-Correlation-ID và CORS cho React SPA",
        "reqs": "SW-001;COM-005;NFR-MAINT-003",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;MAINTAINABILITY",
        "priority": "P1",
        "data": "GET /api/v1/ponds (không kèm và có kèm X-Correlation-ID tùy chỉnh); preflight OPTIONS và GET với Origin: http://localhost:5173 yêu cầu 5 header SPA",
        "expected": "Không kèm header: Kong tự sinh UUID đồng nhất giữa upstream và downstream; kèm header tùy chỉnh: giữ nguyên giá trị; preflight OPTIONS trả Access-Control-Allow-Origin: *, đủ 5 header SPA (Authorization, Content-Type, Idempotency-Key, X-Correlation-ID, X-Step-Up-Token) và expose X-Correlation-ID",
        "srs_ref": "TC-MICRO-04",
    },
    {
        "id": "TC-OOP1-07",
        "method": "test_07_kong_error_handling_and_dns_refresh",
        "title": "Xử lý lỗi Kong (404 route lạ, 502/503 upstream tắt và tự phân giải DNS)",
        "reqs": "SW-001;CON-MICRO-002;NFR-MAINT-003",
        "level": "INTEGRATION",
        "type": "RELIABILITY;FUNCTIONAL",
        "priority": "P1",
        "data": "GET /api/v1/not-found trên 8000/8443; GET /api/v1/alerts khi tắt mock svc-notification rồi bật lại mock svc-notification:8087 không restart Kong",
        "expected": "/api/v1/not-found trả HTTP 404 trên cả 8000 và 8443; /api/v1/alerts khi upstream tắt trả HTTP 502/503 không treo; sau khi bật lại mock upstream, Kong tự phân giải lại theo KONG_DNS_NOT_FOUND_TTL=1 và trả HTTP 200 mà không cần restart",
        "srs_ref": "TC-MICRO-03",
    },
    {
        "id": "TC-OOP1-08A",
        "method": "test_08a_rabbitmq_exchange_and_telemetry_routing",
        "title": "RabbitMQ Event Bus: exchange aquacare.events và định tuyến device.telemetry.ingested",
        "reqs": "SW-003;SW-ENV-004",
        "level": "INTEGRATION",
        "type": "CONTRACT;FUNCTIONAL",
        "priority": "P1",
        "data": "Exchange aquacare.events trong vhost '/'; sự kiện mẫu TelemetryIngested theo contracts/asyncapi.yaml gửi với routing key device.telemetry.ingested",
        "expected": "Exchange aquacare.events tự tạo với type=topic, durable=true, auto_delete=false; publish và consume sự kiện device.telemetry.ingested thành công, giữ nguyên payload",
        "srs_ref": "SW-003",
    },
    {
        "id": "TC-OOP1-08B",
        "method": "test_08b_rabbitmq_auth_no_guest_and_definitions_security",
        "title": "RabbitMQ xác thực, loại bỏ guest và bảo mật definitions.generated.json",
        "reqs": "SW-003;NFR-SEC-001",
        "level": "INTEGRATION",
        "type": "SECURITY",
        "priority": "P1",
        "data": "Tài khoản .env giả lập, guest:guest và mật khẩu sai gọi Management API /api/whoami; rabbitmqctl list_users; tệp /var/lib/rabbitmq/definitions.generated.json",
        "expected": "Xác thực thành công (200) bằng tài khoản .env; từ chối guest:guest và mật khẩu sai (401); list_users không có guest; definitions.generated.json có quyền 0600 và dùng băm rabbit_password_hashing_sha256 (không lưu plaintext)",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP1-08C",
        "method": "test_08c_rabbitmq_durable_persistence_across_down_up",
        "title": "RabbitMQ bền vững queue durable và message persistent sau docker compose down && up -d",
        "reqs": "SW-003;SW-ENV-004;NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "RELIABILITY",
        "priority": "P1",
        "data": "Node rabbit@event-bus; queue durable qa.oop17.persist.durable và thông điệp delivery_mode=2 gắn marker UUID; chạy docker compose down && docker compose up -d",
        "expected": "Node có tên cố định rabbit@event-bus; queue durable và thông điệp persistent (delivery_mode=2) còn nguyên vẹn 100% sau docker compose down && docker compose up -d",
        "srs_ref": "TC-MICRO-03",
    },
    {
        "id": "TC-OOP1-09A",
        "method": "test_09a_mosquitto_tls_8883_auth_qos1_and_passwd",
        "title": "Mosquitto TLS 1.2+ cổng 8883, xác minh CA/SAN, xác thực, QoS 1 và passwd 0600",
        "reqs": "SW-ENV-004;COM-001;NFR-SEC-001;NFR-SEC-003",
        "level": "INTEGRATION",
        "type": "SECURITY;FUNCTIONAL",
        "priority": "P1",
        "data": "Cổng TLS 8883, ca.crt và server.crt tự sinh; client anonymous, sai mật khẩu và tài khoản .env giả lập; topic aquacare/nodes/A1B2C3D4E5F6/telemetry QoS 1",
        "expected": "Cổng 8883 dùng TLS 1.2+, xác minh CA thành công (thất bại khi thiếu CA); SAN đủ DNS:localhost, DNS:mqtt-broker, IP:127.0.0.1; chặn anonymous và sai mật khẩu; pub/sub QoS 1 hợp lệ thành công; /mosquitto/data/passwd quyền 0600 đã băm",
        "srs_ref": "TC-NFR-05;TC-NFR-07",
    },
    {
        "id": "TC-OOP1-09B",
        "method": "test_09b_mosquitto_internal_1883_and_extra_san",
        "title": "Mosquitto cổng nội bộ 1883 trong aquacare-net và mở rộng MQTT_TLS_EXTRA_SAN",
        "reqs": "SW-ENV-004;NFR-SEC-001;NFR-SEC-003",
        "level": "INTEGRATION",
        "type": "SECURITY;RELIABILITY",
        "priority": "P1",
        "data": "Client trong aquacare-net kết nối mqtt-broker:1883 (anonymous và user hợp lệ); MQTT_TLS_EXTRA_SAN='DNS:mqtt.aquacare.local,IP:192.168.1.50' và giá trị sai định dạng 'BAD_PREFIX_NO_TYPE'",
        "expected": "Cổng nội bộ 1883 trong aquacare-net chặn anonymous và nhận user hợp lệ; thêm MQTT_TLS_EXTRA_SAN cấp lại server.crt có thêm SAN mới mà giữ nguyên Dev CA; giá trị SAN sai định dạng thoát fail-fast (exit != 0)",
        "srs_ref": "TC-NFR-05;TC-NFR-07",
    },
    {
        "id": "TC-OOP1-10",
        "method": "test_10_mosquitto_external_ro_certs_dns_only_healthcheck",
        "title": "Mosquitto chứng chỉ CA gắn ngoài chỉ đọc (DNS-only SAN) và healthcheck",
        "reqs": "NFR-SEC-003;NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "SECURITY;MAINTAINABILITY",
        "priority": "P1",
        "data": "Mount /mosquitto/certs:ro gồm ca.crt, server.crt (SAN chỉ chứa DNS:mqtt.ext.aquacare.test, không có 127.0.0.1) và server.key (không có ca.key) kèm MQTT_TLS_HEALTHCHECK_HOST=mqtt.ext.aquacare.test và MQTT_TLS_EXTRA_SAN=DNS:should-be-ignored.local",
        "expected": "Entrypoint không ghi đè chứng chỉ ngoài, bỏ qua MQTT_TLS_EXTRA_SAN và healthcheck.sh đạt exit=0",
        "srs_ref": "TC-NFR-07",
    },
]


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
    openssl_bin = suite_mod.find_openssl()
    openssl_ver = "N/A (OpenSSL trong container eclipse-mosquitto)"
    if openssl_bin:
        r = suite_mod.run_cmd([openssl_bin, "version"], timeout=10)
        if r.returncode == 0:
            openssl_ver = r.stdout.strip()

    os_desc = f"{platform.system()} {platform.release()} ({platform.version()}, {platform.machine()})"
    return {
        "os": os_desc,
        "selinux": selinux,
        "docker_client_version": docker_info["docker_client_version"],
        "docker_server_version": docker_info["docker_server_version"],
        "compose_version": docker_info["compose_version"],
        "openssl": openssl_ver,
        "python": platform.python_version(),
        "pyyaml": getattr(yaml, "__version__", "unknown"),
        "images": {
            "kong": "kong:3.8",
            "rabbitmq": "rabbitmq:3.13-management-alpine",
            "mosquitto": "aquacare-mosquitto:2.0 (FROM eclipse-mosquitto:2.0)",
        },
    }


def format_platform(env_info: dict[str, Any]) -> str:
    return (
        f"{env_info['os']}; SELinux={env_info['selinux']}; "
        f"Docker Engine {env_info['docker_server_version']} (Client {env_info['docker_client_version']}); "
        f"{env_info['compose_version']}; {env_info['openssl']}; "
        f"Python {env_info['python']}; PyYAML {env_info['pyyaml']}"
    )


def compute_provenance(source_dir: Path, sha: str, branch: str) -> dict[str, Any]:
    files: dict[str, Any] = {}
    for rel in PROVENANCE_FILES:
        fp = source_dir / rel
        if fp.is_file():
            files[rel] = {"sha256": sha256_file(fp), "bytes": fp.stat().st_size}
        else:
            files[rel] = {"missing": True}
    return {
        "repository": "ngnsusinn/aquacare-oosd",
        "branch": branch,
        "pr_origin": "#4 (OOP-1, merged into sprint-1)",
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
    parser = argparse.ArgumentParser(description="Chạy bộ kiểm thử tự động OOP-1 (OOP-17) và xuất hồ sơ bằng chứng.")
    parser.add_argument("--source", required=True, help="Đường dẫn tới bản checkout cô lập của ngnsusinn/aquacare-oosd")
    parser.add_argument("--sha", required=True, help="Commit SHA đầy đủ của bản triển khai đang kiểm thử")
    parser.add_argument("--branch", default="sprint-1", help="Nhánh nguồn đã checkout (mặc định sprint-1)")
    parser.add_argument("--evidence", required=True, help="Thư mục lưu bằng chứng (ví dụ docs/testing/sprint-1/oop-17/RUN-20261217-01)")
    parser.add_argument("--run-id", default=None, help="Mã đợt chạy (mặc định lấy tên thư mục evidence)")
    parser.add_argument("--tester", default="Trần Duy Tân", help="Tên người kiểm thử")
    parser.add_argument("--environment", default="LOCAL", choices=["LOCAL", "DEV", "QA", "STAGING", "UAT", "PROD"], help="Môi trường chạy")
    parser.add_argument("--sprint", default="Sprint 1", help="Tên sprint")
    args = parser.parse_args()

    source_dir = Path(args.source).resolve()
    evidence_dir = Path(args.evidence).resolve()
    evidence_dir.mkdir(parents=True, exist_ok=True)
    run_id = args.run_id or evidence_dir.name
    date_part = datetime.now().astimezone().strftime("%Y%m%d")

    os.environ["AQUACARE_SRC"] = str(source_dir)
    suite_mod.CASE_RECORDS.clear()

    env_info = collect_environment()
    platform_str = format_platform(env_info)
    provenance = compute_provenance(source_dir, args.sha, args.branch)

    log_buf = io.StringIO()
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(suite_mod.TestOOP1DockerComposeInfra)
    runner = unittest.TextTestRunner(stream=log_buf, verbosity=2)
    run_started = suite_mod.iso_now()
    unittest_result = runner.run(suite)
    run_finished = suite_mod.iso_now()

    unittest_log_text = log_buf.getvalue()
    (evidence_dir / "unittest.log").write_text(unittest_log_text, encoding="utf-8")

    # Lưu log của 3 container chính
    container_logs_parts = []
    for cname, log_txt in getattr(suite_mod.TestOOP1DockerComposeInfra, "container_logs_archive", {}).items():
        container_logs_parts.append(f"==================== {cname} ====================\n{log_txt}\n")
    (evidence_dir / "containers.log").write_text("\n".join(container_logs_parts), encoding="utf-8")

    inspect_snapshots = getattr(suite_mod.TestOOP1DockerComposeInfra, "inspect_snapshots", {})
    (evidence_dir / "inspect-snapshots.json").write_text(
        json.dumps(inspect_snapshots, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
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

    evidence_urls = ";".join(
        [
            f"{rel_evidence}/unittest.log",
            f"{rel_evidence}/containers.log",
            f"{rel_evidence}/inspect-snapshots.json",
            f"{rel_evidence}/results.json",
            f"{rel_evidence}/environment.json",
            f"{rel_evidence}/provenance.json",
        ]
    )

    preconditions = (
        f"Bản {args.branch} ngnsusinn/aquacare-oosd (PR #4 đã merge, commit {args.sha[:12]}) trong thư mục tạm cô lập; "
        f"Docker Engine {env_info['docker_server_version']} + {env_info['compose_version']}; "
        f"Python {env_info['python']} + PyYAML {env_info['pyyaml']}; các cổng 8000, 8443, 8883 trống và không có container aquacare-* chạy sẵn"
    )

    csv_rows: list[dict[str, str]] = []
    results_cases: list[dict[str, Any]] = []
    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0}

    for idx, meta in enumerate(CASE_ORDER, start=1):
        cid = meta["id"]
        method = meta["method"]
        rec = suite_mod.CASE_RECORDS.get(cid)
        if method in failure_map:
            status, tb = failure_map[method]
            actual = f"{status}: {tb.strip().splitlines()[-1]}"
            started_at = rec["started_at"] if rec else run_started
            finished_at = rec["finished_at"] if rec else run_finished
            duration = str(rec["duration"]) if rec else ""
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
        exe_id = f"EXE-OOP-17-{date_part}-{idx:04d}"
        steps = (
            f"1. Chạy python tests/sprint-1/oop-17/run_oop01_verification.py --source <checkout {args.sha[:12]}> --sha {args.sha} --evidence docs/testing/{rel_evidence}; "
            f"2. Thực thi method {method} trong tests/sprint-1/oop-17/test_oop1_infra.py"
        )
        notes = (
            f"Jira OOP-17 / OOP-1 (label kiem-chung); tham chiếu SRS {meta['srs_ref']}. "
            f"OS={env_info['os']}; SELinux={env_info['selinux']}; Docker={env_info['docker_server_version']}; {env_info['compose_version']}. "
            f"Ngoài phạm vi đợt này (không đánh FAILED): ACL Mosquitto theo MAC (OOP-6/OOP-16), plugin xác thực chữ ký JWT trên Kong (Sprint 2), "
            f"MediaMTX (Sprint 4), tích hợp thực tế 7 microservice. Không sửa mã sản phẩm và không sửa docs/testing/test-results.csv chung."
        )

        row = {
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
            "Evidence_URLs": evidence_urls,
            "Tester": args.tester,
            "Started_At": started_at,
            "Finished_At": finished_at,
            "Duration_Seconds": duration,
            "Review_Status": "",
            "Notes": notes,
        }
        csv_rows.append(row)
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
        "task_qa": "OOP-17",
        "task_feature": "OOP-1",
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
            "ACL Mosquitto theo địa chỉ MAC thiết bị (OOP-6 / OOP-16)",
            "Plugin xác thực chữ ký JWT trên Kong (Sprint 2 cùng svc-identity)",
            "MediaMTX streaming gateway (Sprint 4)",
            "Tích hợp thực tế với 7 microservice sản phẩm",
        ],
        "review": "",
        "completion_status": "COMPLETED_CURRENT_SCOPE" if unittest_result.wasSuccessful() else "HAS_FAILURES",
    }

    (evidence_dir / "environment.json").write_text(json.dumps(env_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "results.json").write_text(json.dumps({"run_id": run_id, "cases": results_cases}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv_bom_crlf(evidence_dir / "test-results.csv", csv_rows)

    sha_map = {}
    for fp in sorted(evidence_dir.iterdir()):
        if fp.is_file() and fp.name != "SHA256SUMS.json":
            sha_map[fp.name] = sha256_file(fp)
    (evidence_dir / "SHA256SUMS.json").write_text(json.dumps(sha_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(unittest_log_text)
    print(
        f"Tổng hợp {run_id}: PASSED={counts['PASSED']}, FAILED={counts['FAILED']}, "
        f"BLOCKED={counts['BLOCKED']}, SKIPPED={counts['SKIPPED']}, "
        f"pass_rate={pass_rate}%, conclusion_rate={conclusion_rate}%"
    )
    sys.exit(0 if unittest_result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
