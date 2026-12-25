"""Runner tổng hợp thực thi và xuất hồ sơ bằng chứng cho kiểm chứng OOP-28 (Task Jira OOP-48).

Ví dụ chạy local:
    python tests/sprint-2/oop-48/run_oop28_verification.py \
        --source /path/to/aquacare-oosd-pr33 \
        --sha f7d31d7759676228e5d2421f977405badc9128493758b926cc79642cb9c4de9e \
        --evidence docs/testing/sprint-2/oop-48/RUN-20261225-01 \
        --run-id RUN-20261225-01 \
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
import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_oop28_pond_config as suite_mod  # noqa: E402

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
    "services/svc-pond-config/pom.xml",
    "services/svc-pond-config/Dockerfile",
    "services/svc-pond-config/src/main/resources/application.yml",
    "services/svc-pond-config/src/main/resources/db/migration/V1__create_pond_config_tables.sql",
    "services/svc-pond-config/src/main/resources/db/migration/V2__seed_provisioned_mac_projection.sql",
    "services/svc-pond-config/src/main/java/com/aquacare/pondconfig/api/PondController.java",
    "services/svc-pond-config/src/main/java/com/aquacare/pondconfig/application/PondService.java",
    "services/svc-pond-config/src/main/java/com/aquacare/pondconfig/domain/PondProfileFactory.java",
    "services/svc-pond-config/src/main/java/com/aquacare/pondconfig/infrastructure/OutboxPublisher.java",
    "services/svc-pond-config/src/main/java/com/aquacare/pondconfig/infrastructure/SecurityConfig.java",
    "services/svc-pond-config/src/main/java/com/aquacare/pondconfig/infrastructure/AccessTokenValidator.java",
    "contracts/openapi.yaml",
    "contracts/asyncapi.yaml",
]

CASE_ORDER: list[dict[str, str]] = [
    {
        "id": "TC-OOP28-01",
        "method": "test_01_schema_seed_health_and_db_privilege_isolation",
        "title": "Khởi tạo schema, nạp 10 MAC mẫu, healthcheck và cô lập quyền DB role svc_pond_config",
        "reqs": "FR-POND-001;NFR-SEC-002",
        "level": "SYSTEM",
        "type": "FUNCTIONAL;SECURITY",
        "priority": "P1",
        "data": "Migration Flyway V1/V2 trên PostgreSQL 15; 10 MAC mẫu trạng thái INSTALLED; role runtime svc_pond_config",
        "expected": "/health/live và /health/ready trả 200 OK; pond_config_schema có đủ 5 bảng kèm uq_ponds_device_mac và fk_ponds_device_mac; provisioned_mac_projection có đúng 10 MAC mẫu INSTALLED; role svc_pond_config bị permission denied khi CREATE TABLE hoặc đọc schema khác",
        "srs_ref": "OOP-28 DB;SW-002",
    },
    {
        "id": "TC-OOP28-02",
        "method": "test_02_create_two_ponds_different_types_with_defaults",
        "title": "Tạo 2 hồ sơ ao khác loại (RAS, NURSERY) trên cùng tài khoản kèm cấu hình mặc định riêng",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "JWT CUSTOMER tài khoản A; POST ao RAS (A1:B2:C3:D4:E5:F6) và ao NURSERY (B1:B2:C3:D4:E5:F6)",
        "expected": "Cả 2 POST trả 201 Created + Location; GET /api/v1/ponds trả 2 ao; mỗi ao có 4 sensor_configs (is_hidden=false, is_sampling_enabled=true, sync_status=APPLIED) và 3 actuator_configs (timer_schedules=[]) đúng ngưỡng/chế độ mặc định (RAS: pH 6.8-7.6, hold=30s, FEEDER=ADAPTIVE; NURSERY: pH 6.8-7.8, hold=45s, FEEDER=TIMER)",
        "srs_ref": "AC #1;TC-POND-01",
    },
    {
        "id": "TC-OOP28-03",
        "method": "test_03_patch_and_delete_pond_cascade_with_outbox",
        "title": "Sửa hồ sơ ao (PATCH hợp lệ/scheme cấm) và xóa ao (DELETE cascade + MacUnbound & audit)",
        "reqs": "FR-POND-001;NFR-SEC-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;SECURITY",
        "priority": "P1",
        "data": "Ao tạm gắn D1:B2:C3:D4:E5:F6; PATCH rtsp:// và https://, scheme cấm javascript:/file://; DELETE ao đang gắn MAC",
        "expected": "PATCH hợp lệ trả 200 giữ nguyên deviceMac; scheme cấm trả 422; DELETE trả 204, GET lại trả 404, 0 dòng còn lại trong ponds/sensor_configs/actuator_configs; outbox_events và RabbitMQ ghi nhận đúng 1 MacUnbound và 1 audit MAC_UNBOUND",
        "srs_ref": "FR-POND-001;OOP-25",
    },
    {
        "id": "TC-OOP28-04A",
        "method": "test_04a_unbind_mac_idempotency_and_events",
        "title": "Gỡ MAC (DELETE /mac), tính lũy đẳng gọi lặp và phát đúng 1 MacUnbound kèm 1 audit",
        "reqs": "FR-POND-001;NFR-SEC-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "Ao NURSERY đang gắn B1:B2:C3:D4:E5:F6; gọi DELETE /api/v1/ponds/{pondId}/mac 2 lần kèm X-Correlation-ID cố định",
        "expected": "Lần 1 trả 204, GET không còn deviceMac, outbox PUBLISHED, queue nhận đúng 1 MacUnbound (pond.mac.unbound) và 1 SensitiveActionPerformed (MAC_UNBOUND, khớp actorUserId/detail/correlationId); lần 2 trả 204 và phát 0 sự kiện mới",
        "srs_ref": "AC #2;TC-NFR-08",
    },
    {
        "id": "TC-OOP28-04B",
        "method": "test_04b_bind_mac_idempotency_and_events",
        "title": "Gắn lại MAC (PUT /mac), tính lũy đẳng gọi lặp và phát đúng 1 MacBound kèm 1 audit",
        "reqs": "FR-POND-001;NFR-SEC-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "Ao NURSERY chưa gắn MAC; gọi PUT /api/v1/ponds/{pondId}/mac với B1:B2:C3:D4:E5:F6 2 lần kèm X-Correlation-ID cố định",
        "expected": "Lần 1 trả 204, queue nhận đúng 1 MacBound (pond.mac.bound) và 1 SensitiveActionPerformed (MAC_BOUND, khớp actorUserId/detail/correlationId); lần 2 trả 204 và phát 0 sự kiện mới",
        "srs_ref": "AC #2;TC-NFR-08",
    },
    {
        "id": "TC-OOP28-05A",
        "method": "test_05a_reject_invalid_mac_format_422",
        "title": "Từ chối MAC sai định dạng với mã 422 trên cả POST và PUT",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "a1:b2:c3:d4:e5:f6, A1-B2-C3-D4-E5-F6, INVALID-MAC trên POST /api/v1/ponds và PUT /api/v1/ponds/{pondId}/mac",
        "expected": "Mọi biến thể trả 422 Unprocessable Entity theo schema Error (không lộ stack trace/SQL); 0 thay đổi trong ponds và 0 sự kiện mới trong outbox_events",
        "srs_ref": "AC #3",
    },
    {
        "id": "TC-OOP28-05B",
        "method": "test_05b_reject_unprovisioned_mac_422",
        "title": "Từ chối MAC ngoài danh mục provisioned_mac_projection với mã 422",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "FF:EE:DD:CC:BB:AA không tồn tại trong provisioned_mac_projection trên POST và PUT",
        "expected": "Cả POST và PUT trả 422 Unprocessable Entity theo schema Error; 0 thay đổi trong ponds và 0 sự kiện mới trong outbox_events",
        "srs_ref": "AC #3",
    },
    {
        "id": "TC-OOP28-05C",
        "method": "test_05c_reject_non_installed_mac_422",
        "title": "Từ chối MAC có lifecycle_status khác INSTALLED (IN_STOCK, MAINTENANCE) với mã 422",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;CONTRACT",
        "priority": "P1",
        "data": "DE:AD:BE:EF:00:01 (IN_STOCK) và DE:AD:BE:EF:00:02 (MAINTENANCE) trên POST và PUT",
        "expected": "Cả POST và PUT trả 422 Unprocessable Entity theo schema Error; 0 thay đổi trong ponds và 0 sự kiện mới trong outbox_events",
        "srs_ref": "AC #3",
    },
    {
        "id": "TC-OOP28-06A",
        "method": "test_06a_reject_duplicate_mac_on_post_409",
        "title": "Từ chối POST tạo ao mới dùng MAC đã gắn cho ao khác với mã 409",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "priority": "P1",
        "data": "POST /api/v1/ponds dùng A1:B2:C3:D4:E5:F6 đang gắn ở ao 1",
        "expected": "Trả 409 Conflict theo schema Error; liên kết MAC trong ponds giữ nguyên và phát 0 sự kiện mới",
        "srs_ref": "AC #3;TC-POND-02",
    },
    {
        "id": "TC-OOP28-06B",
        "method": "test_06b_reject_duplicate_mac_on_put_unbound_pond_409",
        "title": "Từ chối PUT gắn MAC đã gắn cho ao khác vào ao chưa có MAC với mã 409",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "priority": "P1",
        "data": "PUT /api/v1/ponds/{pond2Id}/mac dùng A1:B2:C3:D4:E5:F6 đang gắn ở ao 1",
        "expected": "Trả 409 Conflict theo schema Error; ao 2 vẫn chưa có MAC và phát 0 sự kiện mới",
        "srs_ref": "AC #3;TC-POND-02",
    },
    {
        "id": "TC-OOP28-06C",
        "method": "test_06c_reject_overwrite_bound_pond_mac_409",
        "title": "Từ chối PUT gắn đè MAC mới lên ao đang có MAC cũ chưa gỡ với mã 409",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "priority": "P1",
        "data": "PUT /api/v1/ponds/{pond1Id}/mac gắn C1:B2:C3:D4:E5:F6 vào ao 1 đang gắn A1:B2:C3:D4:E5:F6",
        "expected": "Trả 409 Conflict theo schema Error; ao 1 giữ nguyên A1:B2:C3:D4:E5:F6 và phát 0 sự kiện mới",
        "srs_ref": "AC #3;TC-POND-02",
    },
    {
        "id": "TC-OOP28-07A",
        "method": "test_07a_concurrent_post_same_mac",
        "title": "Gửi đồng thời 2 yêu cầu POST /api/v1/ponds cùng một MAC trên PostgreSQL thật",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "RELIABILITY;FUNCTIONAL",
        "priority": "P1",
        "data": "2 luồng đồng bộ Barrier gọi đồng thời POST /api/v1/ponds dùng AA:BB:CC:DD:EE:01",
        "expected": "Tập kết quả là đúng 1 mã 201 Created và 1 mã 409 Conflict; chỉ 1 dòng trong ponds gắn AA:BB:CC:DD:EE:01; outbox_events và RabbitMQ phát đúng 1 MacBound và 1 SensitiveActionPerformed",
        "srs_ref": "AC #3;TC-POND-02;uq_ponds_device_mac",
    },
    {
        "id": "TC-OOP28-07B",
        "method": "test_07b_concurrent_put_same_mac_two_unbound_ponds",
        "title": "Gửi đồng thời 2 yêu cầu PUT /mac gắn cùng một MAC vào 2 ao chưa có MAC",
        "reqs": "FR-POND-001",
        "level": "INTEGRATION",
        "type": "RELIABILITY;FUNCTIONAL",
        "priority": "P1",
        "data": "2 luồng đồng bộ Barrier gọi đồng thời PUT /api/v1/ponds/{pondId}/mac dùng AA:BB:CC:DD:EE:02 trên 2 ao chưa gắn MAC",
        "expected": "Tập kết quả là đúng 1 mã 204 No Content và 1 mã 409 Conflict; chỉ 1 dòng trong ponds gắn AA:BB:CC:DD:EE:02; outbox_events và RabbitMQ phát đúng 1 MacBound và 1 SensitiveActionPerformed",
        "srs_ref": "AC #3;TC-POND-02;uq_ponds_device_mac",
    },
    {
        "id": "TC-OOP28-08A",
        "method": "test_08a_jwt_authentication_401",
        "title": "Kiểm soát xác thực JWT (thiếu, hết hạn, sai chữ ký, thiếu exp, refresh, step-up) trả 401",
        "reqs": "FR-AUTH-001;NFR-SEC-001",
        "level": "INTEGRATION",
        "type": "SECURITY",
        "priority": "P1",
        "data": "GET /api/v1/ponds với 6 biến thể: thiếu token, hết hạn, sai chữ ký RSA, thiếu claim exp, token_type=REFRESH, token_type=STEP_UP/purpose",
        "expected": "Cả 6 biến thể trả 401 Unauthorized đúng schema Error",
        "srs_ref": "FR-AUTH-001;NFR-SEC-001",
    },
    {
        "id": "TC-OOP28-08B",
        "method": "test_08b_rbac_non_customer_roles_403",
        "title": "Kiểm soát phân quyền RBAC từ chối vai trò ngoài CUSTOMER (ADMIN, SUPPORT) với mã 403",
        "reqs": "NFR-SEC-002",
        "level": "INTEGRATION",
        "type": "SECURITY",
        "priority": "P1",
        "data": "JWT RS256 hợp lệ với role=ADMIN và role=SUPPORT gọi GET /api/v1/ponds",
        "expected": "Cả 2 vai trò ngoài CUSTOMER trả 403 Forbidden đúng schema Error",
        "srs_ref": "NFR-SEC-002",
    },
    {
        "id": "TC-OOP28-08C",
        "method": "test_08c_owner_isolation_between_customers_403",
        "title": "Cô lập dữ liệu ao và MAC giữa 2 tài khoản CUSTOMER (A và B)",
        "reqs": "FR-POND-001;NFR-SEC-002",
        "level": "INTEGRATION",
        "type": "SECURITY;FUNCTIONAL",
        "priority": "P1",
        "data": "JWT CUSTOMER tài khoản B gọi GET/PATCH/DELETE ao A, PUT/DELETE mac ao A, và POST dùng MAC có owner_user_id=A",
        "expected": "Mọi thao tác chéo chủ ao/chủ MAC trả 403 Forbidden; GET /api/v1/ponds của B trả 0 ao của A; dữ liệu ao và MAC của A giữ nguyên",
        "srs_ref": "NFR-SEC-002",
    },
    {
        "id": "TC-OOP28-09",
        "method": "test_09_outbox_relay_rabbitmq_outage_and_recovery",
        "title": "Độ tin cậy OutboxRelay khi RabbitMQ gián đoạn và tự phát bù khi phục hồi",
        "reqs": "FR-POND-001;NFR-SEC-004",
        "level": "SYSTEM",
        "type": "RELIABILITY",
        "priority": "P1",
        "data": "docker stop aquacare-event-bus -> DELETE /api/v1/ponds/{pondId}/mac -> kiểm tra PENDING/retry_count/backoff -> docker start aquacare-event-bus (giữ nguyên svc-pond-config)",
        "expected": "HTTP vẫn trả 204; outbox_events giữ PENDING với retry_count tăng và next_retry_at lùi backoff; trong <= 60s sau khi RabbitMQ phục hồi, OutboxRelay tự phát bù, cập nhật PUBLISHED + published_at, queue nhận đúng 1 sự kiện MAC và 1 sự kiện audit không trùng lặp",
        "srs_ref": "OOP-28 Outbox;TC-NFR-08",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _cmd_out(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
        out = (r.stdout or r.stderr).strip()
        return out.splitlines()[0] if r.returncode == 0 and out else "N/A"
    except Exception:
        return "N/A"


def collect_environment() -> dict[str, Any]:
    openssl_bin = suite_mod.find_openssl()
    return {
        "os": f"{platform.system()} {platform.release()} ({platform.version()}, {platform.machine()})",
        "python": platform.python_version(),
        "docker": _cmd_out(["docker", "version", "--format", "Client {{.Client.Version}} / Server {{.Server.Version}}"]),
        "compose": _cmd_out(["docker", "compose", "version"]),
        "openssl": _cmd_out([openssl_bin, "version"]),
        "images": {
            "postgres": "pgvector/pgvector:pg15",
            "rabbitmq": "rabbitmq:3.13-management-alpine",
            "svc_pond_config": "aquacare-svc-pond-config:0.1.0 (JDK 21, Spring Boot 3.4.5)",
        },
    }


def format_platform(env_info: dict[str, Any]) -> str:
    return (
        f"{env_info['os']}; Docker ({env_info['docker']}); {env_info['compose']}; "
        f"{env_info['openssl']}; Python {env_info['python']}; "
        f"PostgreSQL 15 (pgvector/pgvector:pg15); RabbitMQ 3.13; JDK 21 (Spring Boot 3.4.5)"
    )


def compute_provenance(source_dir: Path, sha: str) -> dict[str, Any]:
    files: dict[str, Any] = {}
    for rel in PROVENANCE_FILES:
        fp = source_dir / rel
        if fp.is_file():
            files[rel] = {"sha256": sha256_file(fp), "bytes": fp.stat().st_size}
        else:
            files[rel] = {"missing": True}
    return {
        "repository": "ngnsusinn/aquacare-oosd",
        "pr": "#33 (OOP-28, Approved, base sprint-2)",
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
    parser = argparse.ArgumentParser(description="Chạy bộ kiểm thử tự động OOP-28 (OOP-48) và xuất bằng chứng.")
    parser.add_argument("--source", required=True, help="Đường dẫn tới bản checkout cô lập PR #33 của ngnsusinn/aquacare-oosd")
    parser.add_argument("--sha", required=True, help="Commit SHA đầy đủ của bản triển khai đang kiểm thử")
    parser.add_argument("--evidence", required=True, help="Thư mục lưu bằng chứng (ví dụ docs/testing/sprint-2/oop-48/RUN-20261225-01)")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--tester", default="Trần Duy Tân")
    parser.add_argument("--environment", default="LOCAL", choices=["LOCAL", "DEV", "QA", "STAGING", "UAT", "PROD"])
    parser.add_argument("--sprint", default="Sprint 2")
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
    provenance = compute_provenance(source_dir, args.sha)

    log_buf = io.StringIO()
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(suite_mod.TestOOP28PondConfig)
    runner = unittest.TextTestRunner(stream=log_buf, verbosity=2)
    run_started = suite_mod.iso_now()
    unittest_result = runner.run(suite)
    run_finished = suite_mod.iso_now()

    unittest_log_text = log_buf.getvalue()
    (evidence_dir / "unittest.log").write_text(unittest_log_text, encoding="utf-8")

    container_logs_parts = []
    for cname, log_txt in getattr(suite_mod.TestOOP28PondConfig, "container_logs_archive", {}).items():
        container_logs_parts.append(f"==================== {cname} ====================\n{log_txt}\n")
    (evidence_dir / "containers.log").write_text("\n".join(container_logs_parts), encoding="utf-8")

    failure_map: dict[str, tuple[str, str]] = {}
    class_level_issue: tuple[str, str] | None = None
    for test, tb in unittest_result.failures + unittest_result.errors:
        m = getattr(test, "_testMethodName", None)
        if m:
            failure_map[m] = ("FAILED", tb)
        else:
            class_level_issue = ("FAILED", tb)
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
            f"{rel_evidence}/results.json",
            f"{rel_evidence}/environment.json",
            f"{rel_evidence}/provenance.json",
        ]
    )

    preconditions = (
        f"Bản triển khai PR #33 ngnsusinn/aquacare-oosd (commit {args.sha[:12]}) trong thư mục tạm cô lập; "
        f"PostgreSQL 15 (schema pond_config_schema, flyway_admin, role svc_pond_config từ OOP-3), RabbitMQ 3.13 (exchange aquacare.events), "
        f"container svc-pond-config cổng 8082; khóa RSA-2048 và mật khẩu giả lập sinh động lúc chạy"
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
        exe_id = f"EXE-OOP-48-{date_part}-{idx:04d}"
        steps = (
            f"1. Chạy python tests/sprint-2/oop-48/run_oop28_verification.py --source <checkout {args.sha[:12]}> --sha {args.sha} --evidence docs/testing/{rel_evidence}; "
            f"2. Thực thi method {method} trong tests/sprint-2/oop-48/test_oop28_pond_config.py"
        )
        notes = (
            f"Jira OOP-48 / OOP-28 (label kiem-chung); đối chiếu {meta['srs_ref']}. "
            f"OS={env_info['os']}; Docker={env_info['docker']}; {env_info['compose']}; {env_info['openssl']}; Python={env_info['python']}. "
            f"Ngoài phạm vi đợt này (không đánh FAILED): Hide/Disable kênh & bố cục dashboard (Sprint 3, OOP-37), nhập kho/DeviceProvisioned (Sprint 5), "
            f"đồng bộ MAC phía svc-iot-device (OOP-29), giao diện web danh sách ao (OOP-30). Không sửa mã sản phẩm và không sửa CSV chung."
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
        "task_qa": "OOP-48",
        "task_feature": "OOP-28",
        "pr_source": "ngnsusinn/aquacare-oosd#33",
        "run": run_id,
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
            "Hide/Disable kênh cảm biến và lưu bố cục thẻ dashboard (Sprint 3, OOP-37)",
            "Nhập kho thiết bị và tiêu thụ sự kiện DeviceProvisioned thay danh mục MAC mẫu (Sprint 5)",
            "Đồng bộ ánh xạ MAC phía svc-iot-device (OOP-29)",
            "Giao diện web danh sách ao (OOP-30)",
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
