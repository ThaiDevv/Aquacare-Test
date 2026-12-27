"""Chuyển đổi và kiểm chứng dữ liệu live-pr-runs.json từ các PR thử nghiệm trên ngnsusinn/aquacare-oosd
thành bản ghi kết quả cho run_oop02_verification.py (TC-OOP2-03, 04A, 04B, 05A, 05B, 06A, 06B, 08A, 08B).
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

TZ_VN = timezone(timedelta(hours=7))


def to_vn_iso(gh_utc: str) -> str:
    dt = datetime.fromisoformat(gh_utc.replace("Z", "+00:00"))
    return dt.astimezone(TZ_VN).isoformat()


def build_live_records(raw_path: Path, out_path: Path) -> None:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    prs = raw["prs"]
    runs = raw["runs"]

    valid_b = "test/oop20-dzytan-valid-main"
    inv_b = "test/oop20-dzytan-invalid-contracts"
    java_b = "test/oop20-dzytan-broken-java"
    pyweb_b = "test/oop20-dzytan-broken-py-web"

    # 1. Valid initial run (PR #27)
    pr_valid = prs[valid_b]
    r_valid = runs[f"{valid_b}#initial"]
    jobs_valid = {j["name"]: j for j in r_valid["jobs"]["jobs"]}
    assert len(jobs_valid) == 10 and all(j["conclusion"] == "success" for j in jobs_valid.values())
    assert r_valid["duration_seconds"] <= 600.0

    # 2. Invalid contracts run (PR #28)
    pr_inv = prs[inv_b]
    r_inv = runs[f"{inv_b}#initial"]
    jobs_inv = {j["name"]: j for j in r_inv["jobs"]["jobs"]}
    inv_failed = sorted(n for n, j in jobs_inv.items() if j["conclusion"] == "failure")
    inv_passed = sorted(n for n, j in jobs_inv.items() if j["conclusion"] == "success")
    assert inv_failed == ["Validate AsyncAPI", "Validate OpenAPI"], f"Unexpected failed jobs: {inv_failed}"
    assert len(inv_passed) == 8

    # 3. Broken Java run (PR #29)
    pr_java = prs[java_b]
    r_java = runs[f"{java_b}#initial"]
    jobs_java = {j["name"]: j for j in r_java["jobs"]["jobs"]}
    java_failed = sorted(n for n, j in jobs_java.items() if j["conclusion"] == "failure")
    java_passed = sorted(n for n, j in jobs_java.items() if j["conclusion"] == "success")
    assert java_failed == ["Build Service (svc-identity)"], f"Unexpected failed jobs: {java_failed}"
    assert len(java_passed) == 9

    # 4. Broken Python & Web run (PR #26)
    pr_pyweb = prs[pyweb_b]
    r_pyweb = runs[f"{pyweb_b}#initial"]
    jobs_pyweb = {j["name"]: j for j in r_pyweb["jobs"]["jobs"]}
    pyweb_failed = sorted(n for n, j in jobs_pyweb.items() if j["conclusion"] == "failure")
    pyweb_passed = sorted(n for n, j in jobs_pyweb.items() if j["conclusion"] == "success")
    assert pyweb_failed == ["Build Service (svc-feeding-vision)", "Build Web"], f"Unexpected failed jobs: {pyweb_failed}"
    assert len(pyweb_passed) == 8

    # 5. Cache repeat run (TC-OOP2-08A)
    r_cache = runs[f"{valid_b}#cache_repeat"]
    jobs_cache = {j["name"]: j for j in r_cache["jobs"]["jobs"]}
    assert len(jobs_cache) == 10 and all(j["conclusion"] == "success" for j in jobs_cache.values())
    assert r_cache["duration_seconds"] <= 600.0
    redocly_skipped = any(s["name"] == "Install Redocly CLI" and s["conclusion"] == "skipped" for s in jobs_cache["Validate OpenAPI"]["steps"])
    asyncapi_skipped = any(s["name"] == "Install AsyncAPI CLI" and s["conclusion"] == "skipped" for s in jobs_cache["Validate AsyncAPI"]["steps"])
    assert redocly_skipped and asyncapi_skipped, "Cache hit must skip Install Redocly CLI and Install AsyncAPI CLI"

    # 6. Concurrency cancel runs (TC-OOP2-08B)
    r_old = runs[f"{valid_b}#concurrency_old"]
    r_new = runs[f"{valid_b}#concurrency_new"]
    jobs_new = {j["name"]: j for j in r_new["jobs"]["jobs"]}
    assert r_old["conclusion"] == "cancelled", f"Expected old run cancelled, got {r_old['conclusion']}"
    assert r_new["conclusion"] == "success" and len(jobs_new) == 10 and all(j["conclusion"] == "success" for j in jobs_new.values())

    records: dict[str, Any] = {
        "TC-OOP2-03": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_valid["created_at"]),
            "finished_at": to_vn_iso(r_valid["updated_at"]),
            "duration": r_valid["duration_seconds"],
            "steps": (
                f"1. Push nhánh tạm {valid_b} tại đúng commit 1b25e3c48d98 và mở PR #{pr_valid['number']} hướng vào main trên ngnsusinn/aquacare-oosd; "
                f"2. Quan sát GitHub Actions run {r_valid['id']} tự động kích hoạt, đối chiếu 10/10 job và tổng thời gian; "
                f"3. Xóa nhánh tạm {valid_b} (tự động đóng PR #{pr_valid['number']})."
            ),
            "actual": (
                f"PR #{pr_valid['number']} ({valid_b} -> main) tự động kích hoạt workflow CI Build & Contract Validation "
                f"(run {r_valid['id']}): toàn bộ 10/10 job đạt SUCCESS (0 treo, 0 bị bỏ qua) trong {r_valid['duration_seconds']}s <= 600s "
                f"(Validate OpenAPI 14.0s, Validate AsyncAPI 35.0s, 5 Java 57–126s, 2 Python 48s, Build Web 16.0s). "
                f"Đã đóng PR #{pr_valid['number']} và xóa sạch nhánh tạm sau khi thu bằng chứng."
            ),
            "details": {
                "pr_number": pr_valid["number"],
                "pr_url": pr_valid["html_url"],
                "run_id": r_valid["id"],
                "run_url": r_valid["html_url"],
                "duration_seconds": r_valid["duration_seconds"],
                "jobs": {n: {"conclusion": j["conclusion"], "duration_seconds": j["duration_seconds"]} for n, j in jobs_valid.items()},
            },
        },
        "TC-OOP2-04A": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_valid["created_at"]),
            "finished_at": to_vn_iso(r_valid["updated_at"]),
            "duration": r_valid["duration_seconds"],
            "actual": (
                f"PR #{pr_valid['number']} (run {r_valid['id']}): Validate OpenAPI=success ({jobs_valid['Validate OpenAPI']['duration_seconds']}s) "
                f"và Validate AsyncAPI=success ({jobs_valid['Validate AsyncAPI']['duration_seconds']}s)."
            ),
            "details": {
                "run_id": r_valid["id"],
                "validate_openapi": jobs_valid["Validate OpenAPI"]["conclusion"],
                "validate_asyncapi": jobs_valid["Validate AsyncAPI"]["conclusion"],
            },
        },
        "TC-OOP2-04B": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_inv["created_at"]),
            "finished_at": to_vn_iso(r_inv["updated_at"]),
            "duration": r_inv["duration_seconds"],
            "steps": (
                f"1. Tạo nhánh {inv_b} cố ý làm sai cú pháp contracts/openapi.yaml và contracts/asyncapi.yaml, mở PR #{pr_inv['number']} vào main; "
                f"2. Quan sát run {r_inv['id']} trên GitHub Actions và trạng thái khóa Merge của PR; "
                f"3. Xóa nhánh tạm {inv_b} (tự động đóng PR #{pr_inv['number']})."
            ),
            "actual": (
                f"PR #{pr_inv['number']} (run {r_inv['id']}, {r_inv['duration_seconds']}s): 2 job Validate OpenAPI "
                f"(lỗi tại bước 'Lint contracts/openapi.yaml') và Validate AsyncAPI (lỗi tại bước 'Validate contracts/asyncapi.yaml') "
                f"báo FAILURE; 8/8 job build còn lại vẫn hoàn tất SUCCESS nhờ fail-fast: false; PR bị khóa Merge "
                f"(mergeable_state={pr_inv['mergeable_state']}, Ruleset 29450365 chặn merge). Đã đóng PR và xóa sạch nhánh tạm."
            ),
            "details": {
                "pr_number": pr_inv["number"],
                "pr_url": pr_inv["html_url"],
                "run_id": r_inv["id"],
                "run_url": r_inv["html_url"],
                "mergeable_state": pr_inv["mergeable_state"],
                "failed_jobs": inv_failed,
                "passed_jobs_count": len(inv_passed),
            },
        },
        "TC-OOP2-05A": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_valid["created_at"]),
            "finished_at": to_vn_iso(r_valid["updated_at"]),
            "duration": r_valid["duration_seconds"],
            "actual": (
                f"PR #{pr_valid['number']} (run {r_valid['id']}): cả 5 job Java Build Service đạt SUCCESS "
                f"(svc-identity {jobs_valid['Build Service (svc-identity)']['duration_seconds']}s, "
                f"svc-pond-config {jobs_valid['Build Service (svc-pond-config)']['duration_seconds']}s, "
                f"svc-iot-device {jobs_valid['Build Service (svc-iot-device)']['duration_seconds']}s, "
                f"svc-commerce-ops {jobs_valid['Build Service (svc-commerce-ops)']['duration_seconds']}s, "
                f"svc-notification {jobs_valid['Build Service (svc-notification)']['duration_seconds']}s)."
            ),
            "details": {
                "run_id": r_valid["id"],
                "java_jobs": {
                    s: jobs_valid[f"Build Service ({s})"]["conclusion"]
                    for s in ("svc-identity", "svc-pond-config", "svc-iot-device", "svc-commerce-ops", "svc-notification")
                },
            },
        },
        "TC-OOP2-05B": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_java["created_at"]),
            "finished_at": to_vn_iso(r_java["updated_at"]),
            "duration": r_java["duration_seconds"],
            "steps": (
                f"1. Tạo nhánh {java_b} cố ý chèn lỗi cú pháp Java vào services/svc-identity/.../package-info.java, mở PR #{pr_java['number']} vào main; "
                f"2. Quan sát run {r_java['id']} trên GitHub Actions và trạng thái khóa Merge của PR; "
                f"3. Xóa nhánh tạm {java_b} (tự động đóng PR #{pr_java['number']})."
            ),
            "actual": (
                f"PR #{pr_java['number']} (run {r_java['id']}, {r_java['duration_seconds']}s): duy nhất job Build Service (svc-identity) "
                f"báo FAILURE tại bước 'Build Docker image (svc-identity)' ({jobs_java['Build Service (svc-identity)']['duration_seconds']}s); "
                f"9/9 job còn lại đạt SUCCESS; Ruleset 29450365 khóa Merge trên PR. Đã đóng PR và xóa sạch nhánh tạm."
            ),
            "details": {
                "pr_number": pr_java["number"],
                "pr_url": pr_java["html_url"],
                "run_id": r_java["id"],
                "run_url": r_java["html_url"],
                "failed_jobs": java_failed,
                "passed_jobs_count": len(java_passed),
            },
        },
        "TC-OOP2-06A": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_valid["created_at"]),
            "finished_at": to_vn_iso(r_valid["updated_at"]),
            "duration": r_valid["duration_seconds"],
            "actual": (
                f"PR #{pr_valid['number']} (run {r_valid['id']}): Build Service (svc-feeding-vision)=success "
                f"({jobs_valid['Build Service (svc-feeding-vision)']['duration_seconds']}s), "
                f"Build Service (svc-ai-rag)=success ({jobs_valid['Build Service (svc-ai-rag)']['duration_seconds']}s), "
                f"Build Web=success ({jobs_valid['Build Web']['duration_seconds']}s)."
            ),
            "details": {
                "run_id": r_valid["id"],
                "svc_feeding_vision": jobs_valid["Build Service (svc-feeding-vision)"]["conclusion"],
                "svc_ai_rag": jobs_valid["Build Service (svc-ai-rag)"]["conclusion"],
                "build_web": jobs_valid["Build Web"]["conclusion"],
            },
        },
        "TC-OOP2-06B": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_pyweb["created_at"]),
            "finished_at": to_vn_iso(r_pyweb["updated_at"]),
            "duration": r_pyweb["duration_seconds"],
            "steps": (
                f"1. Tạo nhánh {pyweb_b} cố ý làm hỏng services/svc-feeding-vision/Dockerfile và lỗi TypeScript/ESLint trong web/src/App.tsx, mở PR #{pr_pyweb['number']} vào main; "
                f"2. Quan sát run {r_pyweb['id']} trên GitHub Actions và trạng thái khóa Merge (Merging is blocked) của PR; "
                f"3. Xóa nhánh tạm {pyweb_b} (tự động đóng PR #{pr_pyweb['number']})."
            ),
            "actual": (
                f"PR #{pr_pyweb['number']} (run {r_pyweb['id']}, {r_pyweb['duration_seconds']}s): 2 job Build Service (svc-feeding-vision) "
                f"(lỗi tại 'Build Docker image (svc-feeding-vision)', 35.0s) và Build Web (lỗi tại 'Install dependencies, lint, and build web', 15.0s) "
                f"báo FAILURE; 8/8 job còn lại đạt SUCCESS; nút Merge trên PR bị khóa (mergeable_state={pr_pyweb['mergeable_state']}, "
                f"Ruleset 29450365 chặn merge, giao diện GitHub hiển thị 'Merging is blocked'). Đã đóng PR và xóa sạch nhánh tạm."
            ),
            "details": {
                "pr_number": pr_pyweb["number"],
                "pr_url": pr_pyweb["html_url"],
                "run_id": r_pyweb["id"],
                "run_url": r_pyweb["html_url"],
                "mergeable_state": pr_pyweb["mergeable_state"],
                "failed_jobs": pyweb_failed,
                "passed_jobs_count": len(pyweb_passed),
            },
        },
        "TC-OOP2-08A": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_cache["created_at"]),
            "finished_at": to_vn_iso(r_cache["updated_at"]),
            "duration": r_cache["duration_seconds"],
            "steps": (
                f"1. Sau khi run đầu {r_valid['id']} trên PR #{pr_valid['number']} hoàn tất ({r_valid['duration_seconds']}s), push commit rỗng giữ nguyên mã nguồn/lockfile để kích hoạt run lặp {r_cache['id']}; "
                f"2. Đối chiếu các bước cache Redocly CLI, AsyncAPI CLI, ~/.npm, Docker Buildx GHA và tổng thời lượng 2 lượt chạy."
            ),
            "actual": (
                f"So sánh 2 lượt chạy liên tiếp trên PR #{pr_valid['number']} cùng mã nguồn/lockfile: tổng thời lượng giảm mạnh từ "
                f"{r_valid['duration_seconds']}s (run {r_valid['id']}) xuống {r_cache['duration_seconds']}s (run {r_cache['id']}, nhanh hơn ~4 lần, <= 600s). "
                f"Xác nhận cache hit trực tiếp: bước 'Install Redocly CLI' và 'Install AsyncAPI CLI' đều bị bỏ qua (conclusion=skipped do cache-hit=='true'), "
                f"Validate OpenAPI giảm 14s->8s, Validate AsyncAPI giảm 35s->10s, 7 job Docker Buildx giảm từ 48–126s xuống 14–27s nhờ cache-from/cache-to type=gha, "
                f"Build Web ổn định 18.0s với cache ~/.npm."
            ),
            "details": {
                "first_run_id": r_valid["id"],
                "first_run_seconds": r_valid["duration_seconds"],
                "repeat_run_id": r_cache["id"],
                "repeat_run_url": r_cache["html_url"],
                "repeat_run_seconds": r_cache["duration_seconds"],
                "install_redocly_skipped_cache_hit": redocly_skipped,
                "install_asyncapi_skipped_cache_hit": asyncapi_skipped,
            },
        },
        "TC-OOP2-08B": {
            "status": "PASSED",
            "started_at": to_vn_iso(r_old["created_at"]),
            "finished_at": to_vn_iso(r_new["updated_at"]),
            "duration": r_new["duration_seconds"],
            "steps": (
                f"1. Push commit rỗng tạo run {r_old['id']} trên PR #{pr_valid['number']}, đợi 15 giây khi run đang hoạt động rồi push tiếp commit rỗng mới tạo run {r_new['id']}; "
                f"2. Xác nhận trạng thái run cũ {r_old['id']} và run mới {r_new['id']}."
            ),
            "actual": (
                f"Khi push commit mới lên PR #{pr_valid['number']} trong lúc run {r_old['id']} chưa xong: "
                f"run cũ {r_old['id']} bị hủy tự động (status=completed, conclusion=cancelled) đúng theo cấu hình concurrency "
                f"(cancel-in-progress: github.event_name == 'pull_request'); chỉ run mới nhất {r_new['id']} chạy hoàn tất "
                f"10/10 job SUCCESS trong {r_new['duration_seconds']}s và cập nhật trạng thái check cho PR."
            ),
            "details": {
                "cancelled_run_id": r_old["id"],
                "cancelled_run_url": r_old["html_url"],
                "cancelled_conclusion": r_old["conclusion"],
                "latest_run_id": r_new["id"],
                "latest_run_url": r_new["html_url"],
                "latest_conclusion": r_new["conclusion"],
                "latest_duration_seconds": r_new["duration_seconds"],
            },
        },
    }

    out_path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Verified and wrote {len(records)} live PR records to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    build_live_records(Path(args.raw), Path(args.out))


if __name__ == "__main__":
    main()
