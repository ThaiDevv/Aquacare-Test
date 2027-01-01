"""Runner điều phối kiểm chứng OOP-63 (OOP-41, Sprint 3).

Chạy suite unittest, phục vụ ws-monitor.html cục bộ (tùy chọn --keep-stack để chụp ảnh GUI),
ghi run.json, summary.json, steps.jsonl, test-results.csv (27 cột UTF-8 BOM CRLF),
bugs/TC-*.md và SHA256SUMS.json.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.server
import json
import os
import platform
import shutil
import socketserver
import subprocess
import sys
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import test_oop63_commands as suite_mod

VN_TZ = timezone(timedelta(hours=7))

CSV_HEADER = [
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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_sha256sums(run_dir: Path) -> None:
    sums: dict[str, str] = {}
    for p in sorted(run_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(run_dir).as_posix()
        if rel == "SHA256SUMS.json":
            continue
        sums[rel] = sha256_file(p)
    (run_dir / "SHA256SUMS.json").write_text(json.dumps(sums, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def _detect_platform() -> str:
    parts = [platform.platform()]
    for label, cmd in [
        ("Python", [sys.executable, "--version"]),
        ("Docker", ["docker", "version", "--format", "{{.Server.Version}}"]),
    ]:
        try:
            out = subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT, timeout=5).strip()
            parts.append(f"{label} {out}")
        except Exception:
            pass
    return "; ".join(parts)


def write_bundle(
    *,
    plan_path: Path,
    run_dir: Path,
    run_id: str,
    build_sha: str,
    tester: str,
    environment: str,
    sprint: str,
    execution_mode: str,
    platform_str: str,
) -> dict[str, Any]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    run_dir.mkdir(parents=True, exist_ok=True)
    created_at = datetime.now(VN_TZ).isoformat(timespec="milliseconds")

    run_meta = {
        "run": run_id,
        "task": "OOP-63",
        "source": "OOP-41",
        "sprint": sprint,
        "build": build_sha,
        "tester": tester,
        "title": "Kiểm thử svc-iot-device: lệnh rơ-le, mặt nạ kênh SET_MASK và ACK (OOP-41)",
        "platform": platform_str,
        "environment": environment,
        "created_at": created_at,
    }
    (run_dir / "run.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    steps_lines: list[str] = []
    csv_rows: list[list[str]] = []
    counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0, "IN_PROGRESS": 0}
    bugs_dir = run_dir / "bugs"

    # Tạo bản mô tả lỗi chuẩn cho các ca FAILED
    bug_descriptions = {
        "TC-POND-06.01": (
            "svc-pond-config không tiêu thụ sự kiện device.sensor-mask.applied để cập nhật sync_status",
            "OOP-37 / OOP-41 (svc-pond-config + svc-iot-device)",
            "PATCH /api/v1/ponds/{pondId}/sensors/TDS trả 200 (PENDING_SYNC), svc-iot-device gửi SET_MASK(13), nhận ACK APPLIED, cập nhật device_runtime_states.active_adc_mask=13 / mask_sync_status=SYNCED và phát sự kiện RabbitMQ device.sensor-mask.applied. Tuy nhiên svc-pond-config chưa có listener nào tiêu thụ device.sensor-mask.applied nên GET /api/v1/ponds/{pondId} giữ nguyên syncStatus='PENDING_SYNC' vô hạn.",
        ),
        "TC-POND-07.01": (
            "GET /ponds/{AO-A} giữ syncStatus='PENDING_SYNC' sau khi bo online lại và ACK SET_MASK(13)",
            "OOP-37 / OOP-41 (svc-pond-config)",
            "Sau khi bo nối lại, svc-iot-device tự gửi SET_MASK(13) và cập nhật DB mask_sync_status=SYNCED thành công, nhưng GET /api/v1/ponds/{AO-A} vẫn trả syncStatus='PENDING_SYNC' (cùng nguyên nhân gốc với TC-POND-06.01).",
        ),
        "TC-POND-07.02": (
            "GET /ponds/{AO-A} giữ syncStatus='PENDING_SYNC' sau đồng bộ cuối adcMask=7",
            "OOP-37 / OOP-41 (svc-pond-config)",
            "Mặt nạ cuối trên GL-NODE và device_runtime_states đều đạt 7 (SYNCED), nhưng GET /api/v1/ponds/{AO-A} không chuyển TDS và LEVEL sang APPLIED (cùng nguyên nhân gốc với TC-POND-06.01).",
        ),
        "TC-POND-07.04": (
            "GET /ponds/{AO-A} giữ syncStatus='PENDING_SYNC' sau restart hai service và ACK SET_MASK(13)",
            "OOP-37 / OOP-41 (svc-pond-config)",
            "Sau restart svc-iot-device + svc-pond-config và nối lại GL-NODE, lệnh SET_MASK(13) vẫn tự gửi và DB đạt SYNCED trong 60s, nhưng GET /api/v1/ponds/{AO-A} vẫn trả PENDING_SYNC (cùng nguyên nhân gốc với TC-POND-06.01).",
        ),
        "TC-POND-06.07": (
            "Sai lệch hành vi tắt kênh khi ao chưa gắn bo giữa POND.md v1.0 và contracts/openapi.yaml PR #58",
            "OOP-37 / đặc tả POND.md",
            "POND.md v1.0 kỳ vọng PATCH /sensors/TDS trên ao chưa gắn bo trả 200 PENDING_SYNC rồi tự gửi SET_MASK khi gắn MAC-3. Thực tế contracts/openapi.yaml PR #58 và PondService.java trả 409 NO_BOUND_DEVICE (0 lệnh MQTT). Cần thống nhất tài liệu ca kiểm thử hoặc yêu cầu sản phẩm ở Sprint 4.",
        ),
    }

    for idx, case in enumerate(plan, start=1):
        tc_id = case["id"]
        rec = suite_mod.CASE_RECORDS.get(tc_id)
        if rec is None:
            status = "BLOCKED"
            started_at = finished_at = created_at
            duration_str = ""
            actual = "Ca chưa được thực thi trong lượt chạy này."
            notes = "Thiếu bản ghi thực thi từ suite."
            ev_files: list[str] = []
        else:
            status = rec["status"]
            started_at = rec["started_at"]
            finished_at = rec["finished_at"]
            duration_str = str(rec["duration_seconds"])
            actual = rec["actual"]
            notes = rec["notes"]
            tc_dir = run_dir / tc_id
            ev_files = sorted(
                p.relative_to(run_dir).as_posix()
                for p in tc_dir.rglob("*")
                if p.is_file()
            ) if tc_dir.exists() else []

        counts[status] = counts.get(status, 0) + 1
        steps_lines.append(json.dumps({"at": started_at, "event": "plan", "case": case}, ensure_ascii=False))
        steps_lines.append(json.dumps({"at": started_at, "event": "begin", "case": tc_id}, ensure_ascii=False))
        step_files = [{"path": rel, "sha256": sha256_file(run_dir / rel)} for rel in ev_files]
        steps_lines.append(
            json.dumps(
                {
                    "at": finished_at,
                    "event": "step",
                    "case": tc_id,
                    "do": "; ".join(case["steps"]),
                    "expect": case["expected"],
                    "actual": actual,
                    "result": "ok" if status == "PASSED" else ("blocked" if status == "BLOCKED" else "fail"),
                    "files": step_files,
                },
                ensure_ascii=False,
            )
        )
        steps_lines.append(
            json.dumps(
                {
                    "at": finished_at,
                    "event": "end",
                    "case": tc_id,
                    "status": status,
                    "actual": actual,
                    "notes": notes,
                    "mode": execution_mode,
                },
                ensure_ascii=False,
            )
        )

        if status == "FAILED":
            bugs_dir.mkdir(parents=True, exist_ok=True)
            title, owner, desc = bug_descriptions.get(tc_id, (f"Ca {tc_id} không đạt", "OOP-41", actual))
            bug_md = "\n".join([
                f"# {tc_id}: {title}",
                "",
                f"- **Task kiểm thử / tính năng:** OOP-63 / {owner}",
                f"- **Build commit (aquacare-oosd PR #58):** `{build_sha}`",
                f"- **Đợt chạy:** `{run_id}`",
                f"- **Execution_ID:** `EXE-OOP-63-{run_id.removeprefix('RUN-')}-{idx:04d}`",
                "- **Trạng thái Jira:** Không tạo Bug Jira trong Sprint 3 (chờ Test Lead gom vào báo cáo tuần 3).",
                "",
                "## Mô tả",
                desc,
                "",
                "## Kết quả mong đợi",
                case["expected"],
                "",
                "## Kết quả thực tế",
                actual,
                "",
                "## Bằng chứng",
                *[f"- `../{rel}`" for rel in ev_files],
                "",
            ])
            (bugs_dir / f"{tc_id}.md").write_text(bug_md, encoding="utf-8", newline="\n")

        ev_urls = ";".join(f"sprint-{sprint}/oop-63/{run_id}/{rel}" for rel in ev_files)
        exec_id = f"EXE-OOP-63-{run_id.removeprefix('RUN-')}-{idx:04d}"
        csv_rows.append([
            exec_id,
            run_id,
            f"Sprint {sprint}",
            build_sha,
            environment,
            platform_str,
            case["requirements"],
            tc_id,
            str(case.get("version", "1.0")),
            case["title"],
            case["level"],
            case["type"],
            execution_mode,
            case["priority"],
            case["preconditions"],
            case["data"],
            "; ".join(f"{i+1}. {s}" for i, s in enumerate(case["steps"])),
            case["expected"],
            actual,
            status,
            ev_urls,
            tester,
            started_at,
            finished_at,
            duration_str,
            "PENDING",
            notes,
        ])

    total = len(plan)
    concluded = counts["PASSED"] + counts["FAILED"]
    pass_rate = f"{(counts['PASSED'] / concluded * 100):.2f}%" if concluded > 0 else "N/A"
    concluded_rate = f"{(concluded / total * 100):.2f}%" if total > 0 else "N/A"
    summary = {
        "run": run_id,
        "total": total,
        **counts,
        "pass_rate": pass_rate,
        "concluded_rate": concluded_rate,
        "executions": len(csv_rows),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    (run_dir / "steps.jsonl").write_text("\n".join(steps_lines) + "\n", encoding="utf-8", newline="\n")

    with (run_dir / "test-results.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\r\n")
        writer.writerow(CSV_HEADER)
        writer.writerows(csv_rows)

    write_sha256sums(run_dir)
    return summary


def start_monitor_server(html_path: Path, state_path: Path, port: int) -> tuple[socketserver.TCPServer, threading.Thread]:
    html_bytes = html_path.read_bytes()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path.startswith("/state.json"):
                data = state_path.read_bytes() if state_path.exists() else b"{}"
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_bytes)

        def log_message(self, *_args: Any) -> None:
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", port), Handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, t


def _parse_allowlist(raw: str) -> set[str]:
    return {item.strip() for item in (raw or "").split(",") if item.strip()}


def evaluate_gate(
    plan: list[dict[str, Any]],
    records: dict[str, dict[str, Any]],
    *,
    errors_count: int,
    skipped_count: int,
    known_failed: set[str],
    known_blocked: set[str],
) -> list[str]:
    """Trả về danh sách lỗi cổng CI; rỗng nghĩa là đạt (chỉ có FAILED/BLOCKED nằm trong allowlist)."""
    problems: list[str] = []
    if errors_count > 0:
        problems.append(f"unittest có {errors_count} ERROR")
    if skipped_count > 0:
        problems.append(f"unittest có {skipped_count} ca bị SKIP")
    expected_ids = [c["id"] for c in plan]
    for tc_id in expected_ids:
        rec = records.get(tc_id)
        if rec is None:
            problems.append(f"{tc_id}: không có kết quả thực thi")
            continue
        st = rec["status"]
        if st == "FAILED" and tc_id not in known_failed:
            problems.append(f"{tc_id}: FAILED ngoài danh sách lỗi đã ghi nhận")
        elif st == "BLOCKED" and tc_id not in known_blocked:
            problems.append(f"{tc_id}: BLOCKED ngoài danh sách đã ghi nhận")
        elif st not in ("PASSED", "FAILED", "BLOCKED"):
            problems.append(f"{tc_id}: trạng thái không được phép ({st})")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy bộ kiểm chứng OOP-63 (OOP-41)")
    parser.add_argument("--source", required=True, type=Path, help="Đường dẫn bản checkout aquacare-oosd ở commit PR #58")
    parser.add_argument("--sha", required=True, help="Full 64-char SHA-256 commit của PR #58")
    parser.add_argument("--plan", type=Path, help="Đường dẫn ke-hoach.json (mặc định <evidence>/ke-hoach.json)")
    parser.add_argument("--evidence", required=True, type=Path, help="Thư mục gốc docs/testing/sprint-3/oop-63 hoặc thư mục artifact CI")
    parser.add_argument("--run-id", default=f"RUN-{datetime.now(VN_TZ).strftime('%Y%m%d')}-01")
    parser.add_argument("--tester", default="Trần Hồng Sơn")
    parser.add_argument("--environment", default="LOCAL")
    parser.add_argument("--sprint", default="3")
    parser.add_argument("--mode", default="HYBRID")
    parser.add_argument("--known-failed", default="", help="Danh sách mã ca FAILED đã ghi nhận (cách nhau dấu phẩy) để CI không chặn")
    parser.add_argument("--known-blocked", default="", help="Danh sách mã ca BLOCKED đã ghi nhận (cách nhau dấu phẩy)")
    parser.add_argument("--keep-stack", action="store_true", help="Giữ cụm Compose chạy sau khi xong để chụp ảnh GUI")
    parser.add_argument("--stack-state-out", type=Path, help="Lưu JSON thông số cụm (cổng, URL) để chụp ảnh Postman/Brave")
    parser.add_argument("--rewrite-only", action="store_true", help="Chỉ cập nhật lại summary/steps/CSV/SHA256SUMS sau khi bổ sung ảnh PNG")
    args = parser.parse_args()

    plan_path = args.plan.resolve() if args.plan else (args.evidence / "ke-hoach.json")
    if not plan_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy tệp kế hoạch kiểm thử: {plan_path}")
    run_dir = args.evidence / args.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    platform_str = _detect_platform()

    if args.rewrite_only:
        summary = write_bundle(
            plan_path=plan_path,
            run_dir=run_dir,
            run_id=args.run_id,
            build_sha=args.sha,
            tester=args.tester,
            environment=args.environment,
            sprint=args.sprint,
            execution_mode=args.mode,
            platform_str=platform_str,
        )
        print(json.dumps(summary, indent=2))
        return

    os.environ["AQUACARE_SRC"] = str(args.source.resolve())
    if args.keep_stack:
        os.environ["OOP63_KEEP_STACK"] = "1"
    if args.stack_state_out:
        os.environ["OOP63_SAVE_STACK_STATE"] = str(args.stack_state_out.resolve())

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    suite_mod.SHARED_CTX["run_dir"] = run_dir
    suite_mod.SHARED_CTX["run_id"] = args.run_id
    suite_mod.SHARED_CTX["plan_map"] = {c["id"]: c for c in plan}

    monitor_state_path = run_dir / "_monitor_state.tmp.json"
    suite_mod.SHARED_CTX["monitor_state_path"] = str(monitor_state_path)

    log_path = run_dir / "unittest.log"
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(suite_mod)
    with log_path.open("w", encoding="utf-8") as log_fh:
        runner = unittest.TextTestRunner(stream=log_fh, verbosity=2)
        result = runner.run(suite)

    # Lưu bản monitor state để hiển thị trên Brave, rồi xóa file tạm khỏi run_dir
    if args.stack_state_out and monitor_state_path.exists():
        shutil.copy2(monitor_state_path, args.stack_state_out.parent / "monitor_state.json")
    if monitor_state_path.exists():
        monitor_state_path.unlink()

    summary = write_bundle(
        plan_path=plan_path,
        run_dir=run_dir,
        run_id=args.run_id,
        build_sha=args.sha,
        tester=args.tester,
        environment=args.environment,
        sprint=args.sprint,
        execution_mode=args.mode,
        platform_str=platform_str,
    )
    print(json.dumps(summary, indent=2))
    print(f"unittest errors={len(result.errors)} failures={len(result.failures)} skipped={len(result.skipped)}")

    problems = evaluate_gate(
        plan,
        suite_mod.CASE_RECORDS,
        errors_count=len(result.errors),
        skipped_count=len(result.skipped),
        known_failed=_parse_allowlist(args.known_failed),
        known_blocked=_parse_allowlist(args.known_blocked),
    )
    if problems:
        print("CI GATE FAILED:", file=sys.stderr)
        for item in problems:
            print("  -", item, file=sys.stderr)
        sys.exit(1)
    print("CI gate OK: mọi ca ngoài allowlist đều PASSED, không có error/skip/unrun.")


if __name__ == "__main__":
    main()
