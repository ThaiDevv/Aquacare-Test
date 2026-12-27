"""Runner tổng hợp thực thi và xuất hồ sơ bằng chứng cho kiểm chứng OOP-2 (Task Jira OOP-20).

Hỗ trợ 2 chế độ:
- --mode ci   : Chạy các ca tự động không cần quyền ghi vào repo OOSD (TC-OOP2-01, 02, 04A, 05A, 06A, 07).
- --mode full : Chạy toàn bộ ca tự động cục bộ (kèm Docker Buildx nếu bật --docker-build) và gộp
                kết quả xác minh PR thật trên GitHub (TC-OOP2-03, 04B, 05B, 06B, 08A, 08B) từ --live-pr-json.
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
import test_oop2_ci_verification as suite_mod  # noqa: E402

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
    ".github/workflows/build.yml",
    "contracts/openapi.yaml",
    "contracts/asyncapi.yaml",
    "services/pom.xml",
    "services/svc-identity/Dockerfile",
    "services/svc-pond-config/Dockerfile",
    "services/svc-iot-device/Dockerfile",
    "services/svc-commerce-ops/Dockerfile",
    "services/svc-notification/Dockerfile",
    "services/svc-feeding-vision/Dockerfile",
    "services/svc-ai-rag/Dockerfile",
    "web/package.json",
    "web/package-lock.json",
]

CASE_ORDER: list[dict[str, str]] = [
    {
        "id": "TC-OOP2-01",
        "method": "test_01_static_workflow_scope_and_security",
        "title": "Rà soát tĩnh cấu hình workflow build.yml, phạm vi repo và bảo mật",
        "reqs": "CON-MICRO-002;CON-TECH-001;NFR-MAINT-002",
        "level": "SYSTEM",
        "type": "SECURITY;MAINTAINABILITY",
        "mode": "AUTOMATED",
        "priority": "P1",
        "data": ".github/workflows/build.yml tại commit PR #18; danh sách tệp thay đổi của PR #18 trên ngnsusinn/aquacare-oosd",
        "expected": "Trigger pull_request và push vào main/sprint-*, có workflow_dispatch; permissions: contents: read; concurrency chỉ hủy run cũ khi event là pull_request; đủ 10 job (2 validate, 7 build service matrix fail-fast: false, 1 build web) với timeout-minutes <= 9 phút; cấu hình cache actions/cache@v6 và type=gha,mode=max; không chạy test ứng dụng, không deploy tự động, không hardcode secret, PR không chứa tệp kiểm thử",
        "srs_ref": "AC #1;AC #3;TC-NFR-15",
    },
    {
        "id": "TC-OOP2-02",
        "method": "test_02_branch_protection_and_required_status_checks",
        "title": "Kiểm tra cấu hình bảo vệ nhánh và 10 required status checks trên nhánh main",
        "reqs": "CON-MICRO-002;NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "SECURITY;MAINTAINABILITY",
        "mode": "AUTOMATED",
        "priority": "P1",
        "data": "GitHub API repos/ngnsusinn/aquacare-oosd/rulesets/29450365, rulesets/29441851 và rules/branches/main",
        "expected": "Ruleset CI Required Status Checks (main) active cho refs/heads/main, bắt buộc đủ 10/10 check khớp chính xác tên job với integration_id=15368; Ruleset bảo vệ nhánh active chặn xóa (deletion) và force-push (non_fast_forward) trên main",
        "srs_ref": "AC #2;TC-MICRO-03",
    },
    {
        "id": "TC-OOP2-03",
        "method": "",
        "title": "Tự động kích hoạt pipeline khi mở PR hợp lệ vào nhánh main và hoàn tất dưới 10 phút",
        "reqs": "CON-MICRO-002;NFR-MAINT-002;NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "FUNCTIONAL;PERFORMANCE",
        "mode": "HYBRID",
        "priority": "P1",
        "data": "PR thử nghiệm hợp lệ mở từ commit PR #18 (1b25e3c48d98) hướng vào nhánh main trên ngnsusinn/aquacare-oosd",
        "expected": "Workflow CI Build & Contract Validation tự động kích hoạt không cần thao tác tay; toàn bộ 10/10 check đạt SUCCESS (0 check treo/bỏ qua); tổng thời gian hoàn tất <= 600 giây (10 phút); đóng PR và xóa nhánh thử sau khi thu bằng chứng",
        "srs_ref": "AC #1;AC #3;TC-NFR-15;TC-MICRO-03",
    },
    {
        "id": "TC-OOP2-04A",
        "method": "test_04a_local_contract_validation_valid",
        "title": "Xác thực hợp đồng OpenAPI 3.1 và AsyncAPI 2.6 ở trạng thái hợp lệ",
        "reqs": "NFR-MAINT-002",
        "level": "INTEGRATION",
        "type": "CONTRACT",
        "mode": "HYBRID",
        "priority": "P1",
        "data": "contracts/openapi.yaml (@redocly/cli@1.25.0) và contracts/asyncapi.yaml (@asyncapi/cli@6.3.1) tại commit 1b25e3c48d98 (chạy cục bộ và trên GitHub Actions PR hợp lệ)",
        "expected": "Cả Validate OpenAPI (@redocly/cli@1.25.0 lint contracts/openapi.yaml) và Validate AsyncAPI (@asyncapi/cli@6.3.1 validate contracts/asyncapi.yaml) đều đạt exit code 0 và SUCCESS",
        "srs_ref": "AC #2;AC #4;TC-NFR-15",
    },
    {
        "id": "TC-OOP2-04B",
        "method": "",
        "title": "Phát hiện lỗi cú pháp OpenAPI 3.1 và AsyncAPI 2.6 trên PR vào main và khóa Merge",
        "reqs": "NFR-MAINT-002",
        "level": "SYSTEM",
        "type": "CONTRACT;FUNCTIONAL",
        "mode": "HYBRID",
        "priority": "P1",
        "data": "PR thử nghiệm vào main trên ngnsusinn/aquacare-oosd cố ý làm sai cú pháp contracts/openapi.yaml và contracts/asyncapi.yaml",
        "expected": "2 job Validate OpenAPI và Validate AsyncAPI báo FAILURE đúng bước kiểm tra hợp đồng; 8/8 job build còn lại vẫn hoàn tất SUCCESS nhờ fail-fast: false; nút Merge trên PR bị khóa (BLOCKED); đóng PR và xóa nhánh thử sau kiểm tra",
        "srs_ref": "AC #2;AC #4;TC-NFR-15",
    },
    {
        "id": "TC-OOP2-05A",
        "method": "test_05a_java_docker_buildx",
        "title": "Build Docker image 5 dịch vụ Java bằng Docker Buildx (context ./services)",
        "reqs": "SW-ENV-008;CON-TECH-001;NFR-MAINT-003",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;COMPATIBILITY",
        "mode": "HYBRID",
        "priority": "P1",
        "data": "5 dịch vụ Java: svc-identity, svc-pond-config, svc-iot-device, svc-commerce-ops, svc-notification (context ./services, build-contexts contracts=./contracts, push: false, outputs: type=cacheonly)",
        "expected": "Cả 5 job Build Service Java dùng Docker Buildx với context ./services, build-contexts contracts=./contracts, push: false, outputs: type=cacheonly và đều đạt SUCCESS (cục bộ và trên GitHub Actions)",
        "srs_ref": "AC #2;TC-MICRO-03",
    },
    {
        "id": "TC-OOP2-05B",
        "method": "",
        "title": "Phát hiện lỗi build dịch vụ Java (svc-identity) trên PR vào main và khóa Merge",
        "reqs": "SW-ENV-008;CON-TECH-001;NFR-MAINT-003",
        "level": "SYSTEM",
        "type": "FUNCTIONAL;RELIABILITY",
        "mode": "HYBRID",
        "priority": "P1",
        "data": "PR thử nghiệm vào main trên ngnsusinn/aquacare-oosd cố ý làm hỏng biên dịch Java trong services/svc-identity",
        "expected": "Chỉ job Build Service (svc-identity) báo FAILURE; 9/9 job còn lại đạt SUCCESS; nút Merge trên PR bị khóa (BLOCKED); đóng PR và xóa nhánh thử sau kiểm tra",
        "srs_ref": "AC #2;AC #4;TC-MICRO-03",
    },
    {
        "id": "TC-OOP2-06A",
        "method": "test_06a_python_docker_and_web_build",
        "title": "Build Docker image 2 dịch vụ Python và build/lint ứng dụng Web (web/)",
        "reqs": "SW-ENV-001;SW-ENV-006;CON-TECH-001;NFR-MAINT-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;COMPATIBILITY",
        "mode": "HYBRID",
        "priority": "P1",
        "data": "2 dịch vụ Python (svc-feeding-vision, svc-ai-rag với context ./services/<svc>) và ứng dụng Web web/ (npm ci, npm run lint, npm run build)",
        "expected": "Cả 2 job Build Service Python và job Build Web đều đạt SUCCESS (cục bộ và trên GitHub Actions)",
        "srs_ref": "AC #2",
    },
    {
        "id": "TC-OOP2-06B",
        "method": "",
        "title": "Phát hiện lỗi build dịch vụ Python (svc-feeding-vision) và lỗi lint/build Web, khóa Merge",
        "reqs": "SW-ENV-001;SW-ENV-006;CON-TECH-001;NFR-MAINT-002",
        "level": "SYSTEM",
        "type": "FUNCTIONAL;RELIABILITY",
        "mode": "HYBRID",
        "priority": "P1",
        "data": "PR thử nghiệm vào main trên ngnsusinn/aquacare-oosd cố ý làm hỏng build services/svc-feeding-vision và lỗi lint/build trong web/",
        "expected": "2 job Build Service (svc-feeding-vision) và Build Web báo FAILURE; 8/8 job còn lại đạt SUCCESS; nút Merge trên PR bị khóa (BLOCKED); đóng PR và xóa nhánh thử sau kiểm tra",
        "srs_ref": "AC #2;AC #4",
    },
    {
        "id": "TC-OOP2-07",
        "method": "test_07_fail_fast_missing_required_files",
        "title": "Cơ chế fail-fast khi thiếu tệp bắt buộc (exit code 1 kèm ::error::)",
        "reqs": "NFR-MAINT-002",
        "level": "INTEGRATION",
        "type": "RELIABILITY;MAINTAINABILITY",
        "mode": "AUTOMATED",
        "priority": "P1",
        "data": "11 kịch bản thiếu tệp: contracts/openapi.yaml, contracts/asyncapi.yaml, 7 Dockerfile dịch vụ, thư mục web/ & web-app/, và web/package.json thực thi trực tiếp bằng đoạn shell của build.yml",
        "expected": "Khi thiếu bất kỳ tệp bắt buộc nào, bước kiểm tra tương ứng phải thoát với exit code 1 kèm thông báo ::error:: thay vì bỏ qua âm thầm và trả SUCCESS",
        "srs_ref": "AC #2;AC #4",
    },
    {
        "id": "TC-OOP2-08A",
        "method": "",
        "title": "Hiệu quả cache khi chạy lặp lại (Redocly, AsyncAPI, npm, Docker Buildx GHA)",
        "reqs": "CON-MICRO-002",
        "level": "SYSTEM",
        "type": "PERFORMANCE;MAINTAINABILITY",
        "mode": "HYBRID",
        "priority": "P2",
        "data": "2 lần chạy CI liên tiếp trên cùng mã nguồn/lockfile của PR thử nghiệm hợp lệ vào main",
        "expected": "Các bước cache Redocly CLI, AsyncAPI CLI, ~/.npm và Docker Buildx GHA cache (cache-from: type=gha,scope=...) ghi nhận cache hit và tổng thời lượng pipeline ổn định <= 600 giây (10 phút)",
        "srs_ref": "AC #3",
    },
    {
        "id": "TC-OOP2-08B",
        "method": "",
        "title": "Cơ chế concurrency tự động hủy run cũ (CANCELLED) khi push commit mới lên cùng PR",
        "reqs": "CON-MICRO-002",
        "level": "SYSTEM",
        "type": "RELIABILITY;PERFORMANCE",
        "mode": "HYBRID",
        "priority": "P2",
        "data": "Push thêm commit mới lên PR thử nghiệm vào main khi workflow run trước đang ở trạng thái in_progress/queued",
        "expected": "Run cũ bị hủy tự động (CANCELLED) theo cấu hình concurrency; chỉ run mới nhất hoàn tất SUCCESS và cập nhật trạng thái check cho PR",
        "srs_ref": "AC #3",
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
        return r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else "N/A"
    except Exception:
        return "N/A"


def collect_environment() -> dict[str, Any]:
    npm_bin = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
    return {
        "os": f"{platform.system()} {platform.release()} ({platform.version()}, {platform.machine()})",
        "python": platform.python_version(),
        "pyyaml": getattr(yaml, "__version__", "unknown"),
        "node": _cmd_out(["node", "-v"]),
        "npm": _cmd_out([npm_bin, "-v"]),
        "git": _cmd_out(["git", "--version"]),
        "docker": _cmd_out(["docker", "version", "--format", "Client {{.Client.Version}} / Server {{.Server.Version}}"]),
        "docker_buildx": _cmd_out(["docker", "buildx", "version"]),
        "gh_cli": _cmd_out(["gh", "--version"]),
    }


def format_platform(env_info: dict[str, Any]) -> str:
    return (
        f"{env_info['os']}; GitHub Actions (ubuntu-latest); "
        f"Node.js {env_info['node']}; npm {env_info['npm']}; "
        f"Docker ({env_info['docker']}); {env_info['docker_buildx']}; "
        f"Python {env_info['python']}; PyYAML {env_info['pyyaml']}; {env_info['git']}"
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
        "repository": suite_mod.REPO_SLUG,
        "pr": f"#{suite_mod.PR_NUMBER}",
        "target_branch": "sprint-1",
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
    parser = argparse.ArgumentParser(description="Chạy bộ kiểm thử tự động OOP-2 (OOP-20) và xuất bằng chứng.")
    parser.add_argument("--source", required=True, help="Đường dẫn tới bản checkout cô lập PR #18 của ngnsusinn/aquacare-oosd")
    parser.add_argument("--sha", required=True, help="Commit SHA đầy đủ của bản triển khai đang kiểm thử")
    parser.add_argument("--evidence", required=True, help="Thư mục lưu bằng chứng (ví dụ docs/testing/sprint-1/oop-20/RUN-20261220-01)")
    parser.add_argument("--run-id", default=None, help="Mã đợt chạy (mặc định lấy tên thư mục evidence)")
    parser.add_argument("--tester", default="Trần Duy Tân", help="Tên người kiểm thử")
    parser.add_argument("--environment", default="LOCAL", choices=["LOCAL", "DEV", "QA", "STAGING", "UAT", "PROD"])
    parser.add_argument("--sprint", default="Sprint 1")
    parser.add_argument("--mode", default="full", choices=["ci", "full"])
    parser.add_argument("--docker-build", action="store_true", help="Bật build Docker Buildx cục bộ cho 7 dịch vụ trong TC-OOP2-05A và TC-OOP2-06A")
    parser.add_argument("--live-pr-json", default=None, help="Đường dẫn tệp JSON chứa kết quả chạy PR thật trên GitHub cho TC-OOP2-03/04B/05B/06B/08A/08B")
    args = parser.parse_args()

    source_dir = Path(args.source).resolve()
    evidence_dir = Path(args.evidence).resolve()
    evidence_dir.mkdir(parents=True, exist_ok=True)
    run_id = args.run_id or evidence_dir.name
    date_part = datetime.now().astimezone().strftime("%Y%m%d")

    os.environ["AQUACARE_SRC"] = str(source_dir)
    os.environ["OOP20_RUN_DOCKER_BUILD"] = "1" if args.docker_build else "0"
    suite_mod.CASE_RECORDS.clear()
    suite_mod.CAPTURED_ARTIFACTS.clear()

    env_info = collect_environment()
    platform_str = format_platform(env_info)
    provenance = compute_provenance(source_dir, args.sha)

    live_pr_data: dict[str, Any] = {}
    if args.live_pr_json and Path(args.live_pr_json).is_file():
        live_pr_data = json.loads(Path(args.live_pr_json).read_text(encoding="utf-8"))

    # Chạy bộ unittest tự động
    log_buf = io.StringIO()
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(suite_mod.TestOOP2GitHubActionsCI)
    runner = unittest.TextTestRunner(stream=log_buf, verbosity=2)
    run_started = suite_mod.iso_now()
    unittest_result = runner.run(suite)
    run_finished = suite_mod.iso_now()

    unittest_log_text = log_buf.getvalue()
    (evidence_dir / "unittest.log").write_text(unittest_log_text, encoding="utf-8")

    if "rulesets" in suite_mod.CAPTURED_ARTIFACTS:
        (evidence_dir / "rulesets.json").write_text(
            json.dumps(suite_mod.CAPTURED_ARTIFACTS["rulesets"], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    failure_map: dict[str, tuple[str, str]] = {}
    for test, tb in unittest_result.failures + unittest_result.errors:
        m = getattr(test, "_testMethodName", None)
        if m:
            failure_map[m] = ("FAILED", tb)

    docs_testing_dir = REPO_ROOT / "docs" / "testing"
    try:
        rel_evidence = evidence_dir.relative_to(docs_testing_dir).as_posix()
    except ValueError:
        rel_evidence = evidence_dir.name

    base_evidence = [
        f"{rel_evidence}/unittest.log",
        f"{rel_evidence}/rulesets.json",
        f"{rel_evidence}/results.json",
        f"{rel_evidence}/environment.json",
        f"{rel_evidence}/provenance.json",
    ]
    if (evidence_dir / "live-pr-runs.json").is_file():
        base_evidence.append(f"{rel_evidence}/live-pr-runs.json")

    preconditions = (
        f"Bản triển khai PR #18 trên ngnsusinn/aquacare-oosd (commit {args.sha[:12]}) trong thư mục tạm cô lập; "
        f"Node.js {env_info['node']}, npm {env_info['npm']}, Docker Buildx ({env_info['docker_buildx']}), Python {env_info['python']}; "
        f"OOP-4 và OOP-5 đã hoàn thành (Done); tài khoản GitHub dzytan có quyền push nhánh và mở/đóng PR trên ngnsusinn/aquacare-oosd"
    )

    selected_cases = [c for c in CASE_ORDER if (args.mode == "full" or c["method"])]

    csv_rows: list[dict[str, str]] = []
    results_cases: list[dict[str, Any]] = []
    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0}

    for idx, meta in enumerate(selected_cases, start=1):
        cid = meta["id"]
        method = meta["method"]
        rec = suite_mod.CASE_RECORDS.get(cid)
        live_rec = live_pr_data.get(cid)
        extra_ev: list[str] = []

        if method and method in failure_map:
            status, tb = failure_map[method]
            actual = f"{status}: {tb.strip().splitlines()[-1]}"
            started_at = rec["started_at"] if rec else run_started
            finished_at = rec["finished_at"] if rec else run_finished
            duration = str(rec["duration"]) if rec else ""
            details = {"traceback": tb, **(rec.get("details", {}) if rec else {})}
        elif rec and live_rec:
            # Kết hợp cả xác minh cục bộ và xác minh live PR GitHub (ví dụ 04A, 05A, 06A)
            status = "PASSED" if (rec["status"] == "PASSED" and live_rec["status"] == "PASSED") else "FAILED"
            actual = f"{rec['actual']} | GitHub Actions: {live_rec['actual']}"
            started_at = rec["started_at"]
            finished_at = live_rec.get("finished_at") or rec["finished_at"]
            duration = str(rec["duration"])
            details = {"local": rec.get("details", {}), "github_actions": live_rec.get("details", {})}
            extra_ev = live_rec.get("extra_evidence", [])
        elif rec:
            status = rec["status"]
            actual = rec["actual"]
            started_at = rec["started_at"]
            finished_at = rec["finished_at"]
            duration = str(rec["duration"])
            details = rec.get("details", {})
        elif live_rec:
            status = live_rec["status"]
            actual = live_rec["actual"]
            started_at = live_rec["started_at"]
            finished_at = live_rec["finished_at"]
            duration = str(live_rec.get("duration", ""))
            details = live_rec.get("details", {})
            extra_ev = live_rec.get("extra_evidence", [])
        else:
            status = "BLOCKED"
            actual = "Chưa có dữ liệu chạy PR trực tiếp trên GitHub Actions (--live-pr-json chưa cung cấp)."
            started_at = run_started
            finished_at = run_finished
            duration = "0"
            details = {}

        counts[status] = counts.get(status, 0) + 1
        exe_id = f"EXE-OOP-20-{date_part}-{idx:04d}"

        if method and live_rec:
            steps = (
                f"1. Chạy python tests/sprint-1/oop-20/run_oop02_verification.py (method {method}); "
                f"2. Mở PR thử nghiệm hướng vào main trên ngnsusinn/aquacare-oosd và đối chiếu kết quả job trên GitHub Actions"
            )
        elif method:
            steps = (
                f"1. Chạy python tests/sprint-1/oop-20/run_oop02_verification.py --source <checkout {args.sha[:12]}> --sha {args.sha}; "
                f"2. Thực thi method {method} trong tests/sprint-1/oop-20/test_oop2_ci_verification.py"
            )
        else:
            steps = live_rec.get("steps") if live_rec and live_rec.get("steps") else (
                f"1. Tạo nhánh thử nghiệm từ commit {args.sha[:12]} và mở PR hướng vào main trên ngnsusinn/aquacare-oosd; "
                f"2. Quan sát GitHub Actions run, trạng thái nút Merge (Rulesets), thu thập bằng chứng rồi đóng PR và xóa nhánh thử"
            )

        ev_list = list(base_evidence) + [f"{rel_evidence}/{p}" for p in extra_ev]
        notes = (
            f"Jira OOP-20 / OOP-2 (label kiem-chung); đối chiếu {meta['srs_ref']}. "
            f"OS={env_info['os']}; Node={env_info['node']}; npm={env_info['npm']}; Docker={env_info['docker']}; Buildx={env_info['docker_buildx']}. "
            f"Ngoài phạm vi đợt này (không đánh FAILED): chạy bộ unit/integration/contract test ứng dụng (thuộc ThaiDevv/Aquacare-Test) và triển khai tự động (CD). "
            f"Không sửa mã sản phẩm và không sửa docs/testing/test-results.csv chung."
        )
        if live_rec and live_rec.get("note_extra"):
            notes += " " + live_rec["note_extra"]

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
            "Execution_Mode": "AUTOMATED" if args.mode == "ci" else meta["mode"],
            "Priority": meta["priority"],
            "Preconditions": preconditions,
            "Test_Data": meta["data"],
            "Test_Steps": steps,
            "Expected_Result": meta["expected"],
            "Actual_Result": actual,
            "Status": status,
            "Evidence_URLs": ";".join(ev_list),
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
                "method": method or "github_actions_pr",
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

    total = len(selected_cases)
    concluded = counts["PASSED"] + counts["FAILED"]
    pass_rate = round((counts["PASSED"] / concluded) * 100.0, 2) if concluded else None
    conclusion_rate = round((concluded / total) * 100.0, 2) if total else 0.0

    summary = {
        "task_qa": "OOP-20",
        "task_feature": "OOP-2",
        "mode": args.mode,
        "run": run_id,
        "pr_source": "ngnsusinn/aquacare-oosd#18",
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
            "Chạy bộ kiểm thử đơn vị/tích hợp/hợp đồng ứng dụng (nằm ở repo ThaiDevv/Aquacare-Test)",
            "Triển khai tự động (CD)",
        ],
        "review": "",
        "completion_status": "COMPLETED_CURRENT_SCOPE" if (counts["FAILED"] == 0 and counts["BLOCKED"] == 0) else "HAS_ISSUES",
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
        f"Tổng hợp {run_id} ({args.mode}): PASSED={counts['PASSED']}, FAILED={counts['FAILED']}, "
        f"BLOCKED={counts['BLOCKED']}, SKIPPED={counts['SKIPPED']}, "
        f"pass_rate={pass_rate}%, conclusion_rate={conclusion_rate}%"
    )
    sys.exit(0 if (unittest_result.wasSuccessful() and counts["FAILED"] == 0) else 1)


if __name__ == "__main__":
    main()
