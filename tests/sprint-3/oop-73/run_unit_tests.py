#!/usr/bin/env python3
"""Biên dịch và chạy unit test thuần đồng hồ giả cho ThresholdEvaluator (TC-MON-03.02, TC-MON-03.03).

Dùng container `maven:3.9.9-eclipse-temurin-21-alpine` biên dịch trực tiếp mã nguồn
`services/svc-iot-device` từ ảnh chụp OOSD (không sửa mã sản phẩm) cùng `ThresholdEvaluatorUnitTest.java`,
lưu log và JSON kết quả, và trả mã thoát khác 0 nếu biên dịch hoặc bất kỳ ca test nào thất bại.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

VN_TZ = timezone(timedelta(hours=7))


def now_iso() -> str:
    return datetime.now(VN_TZ).isoformat(timespec="milliseconds")


def main() -> int:
    ap = argparse.ArgumentParser(description="Chạy unit test Java TC-MON-03.02 và TC-MON-03.03.")
    ap.add_argument("--oosd-root", type=Path, required=True, help="Thư mục gốc ảnh chụp mã OOSD có OOP-43")
    ap.add_argument("--out-dir", type=Path, required=True, help="Thư mục lưu log và JSON bằng chứng")
    args = ap.parse_args()

    oosd_root = args.oosd_root.resolve()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    unit_src_dir = Path(__file__).resolve().parent / "unit"

    started_at = now_iso()
    t0 = time.monotonic()

    shell_cmd = (
        "set -e; "
        "cp -r /oosd/services /tmp/work-services; "
        "mkdir -p /tmp/work-services/svc-iot-device/src/test/java; "
        "cp -r /unit-tests/* /tmp/work-services/svc-iot-device/src/test/java/; "
        "mvn -B -ntp -Dcheckstyle.skip -DskipTests -f /tmp/work-services/pom.xml -pl svc-common -am install; "
        "mvn -B -ntp -Dcheckstyle.skip -f /tmp/work-services/pom.xml -pl svc-iot-device test-compile "
        "dependency:build-classpath -Dmdep.outputFile=/tmp/cp.txt; "
        "CP=$(cat /tmp/cp.txt); "
        "echo '---COMPILE_OK---'; "
        "set +e; "
        "java -cp \"/tmp/work-services/svc-iot-device/target/test-classes:/tmp/work-services/svc-iot-device/target/classes:/tmp/work-services/svc-common/target/classes:$CP\" "
        "com.aquacare.iotdevice.application.ThresholdEvaluatorUnitTest --json-out /out/unit-results.json; "
        "RC=$?; echo \"---TEST_EXIT=$RC---\"; exit $RC"
    )

    proc = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{oosd_root}:/oosd:ro",
            "-v",
            f"{unit_src_dir}:/unit-tests:ro",
            "-v",
            f"{out_dir}:/out",
            "maven:3.9.9-eclipse-temurin-21-alpine",
            "sh",
            "-c",
            shell_cmd,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )

    finished_at = now_iso()
    duration_sec = round(time.monotonic() - t0, 3)

    if "---COMPILE_OK---" in proc.stdout:
        compile_rc = 0
        compile_out, run_out = proc.stdout.split("---COMPILE_OK---", 1)
        run_rc = proc.returncode
    else:
        compile_rc = proc.returncode or 1
        compile_out = proc.stdout
        run_out = ""
        run_rc = compile_rc

    results_path = out_dir / "unit-results.json"
    parsed = json.loads(results_path.read_text(encoding="utf-8")) if results_path.is_file() else {}

    meta = {
        "runner": "Docker (maven:3.9.9-eclipse-temurin-21-alpine)",
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": duration_sec,
        "compile_returncode": compile_rc,
        "run_returncode": run_rc,
        "summary": {
            "total": parsed.get("total", 0),
            "passed": parsed.get("passed", 0),
            "failed": parsed.get("failed", 0),
        },
        "cases": parsed.get("cases", []),
    }
    (out_dir / "evidence.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    log_lines = [
        f"=== OOP-73 Unit Tests ({started_at} -> {finished_at}, {duration_sec}s) ===",
        f"Compile exit code: {compile_rc}",
        f"Run exit code: {run_rc}",
        "--- Run Output ---",
        run_out.strip() if run_out.strip() else compile_out.strip(),
    ]
    if proc.stderr.strip():
        log_lines.append("--- STDERR ---")
        log_lines.append(proc.stderr.strip())
    (out_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    print(run_out.strip() if run_out.strip() else (compile_out.strip() + "\n" + proc.stderr.strip()))
    if compile_rc != 0:
        return 2
    if run_rc != 0:
        return run_rc
    if not parsed or parsed.get("failed", 0) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
