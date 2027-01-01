#!/usr/bin/env python3
"""Biên dịch và chạy bộ unit test C++ trên máy tính cho `firmware/esp32-iot/`.

Tự động dùng `g++` cục bộ nếu có; nếu không có `g++` trên Windows/host, tự build
container biên dịch siêu nhẹ từ `alpine:3.20` (hoặc `ubuntu:24.04`) với `g++`
để chạy sạch sẽ, tách biệt và lưu đầy đủ log biên dịch + JSON kết quả.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

VN_TZ = timezone(timedelta(hours=7))


def now_iso() -> str:
    return datetime.now(VN_TZ).isoformat(timespec="milliseconds")


def firmware_dir() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description="Chạy unit test C++ host cho firmware/esp32-iot.")
    ap.add_argument("--out-dir", type=Path, required=True, help="Thư mục lưu log biên dịch và JSON kết quả")
    args = ap.parse_args()

    fw_dir = firmware_dir()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    started_at = now_iso()
    t0 = time.monotonic()

    sources = [
        "config_store.cpp",
        "uart_bridge.cpp",
        "serial_cli.cpp",
        "portal_web.cpp",
        "tests/test_esp32_oop33.cpp",
    ]

    host_gpp = shutil.which("g++")
    compiler_env = ""
    compile_stdout = ""
    compile_stderr = ""
    run_stdout = ""
    run_stderr = ""
    compile_rc = 0
    run_rc = 0
    result_json_path = out_dir / "results.json"

    if host_gpp:
        compiler_env = f"Host g++ ({host_gpp})"
        with tempfile.TemporaryDirectory(prefix="esp32-ut-") as tmp:
            bin_path = Path(tmp) / ("test_esp32_oop33.exe" if sys.platform == "win32" else "test_esp32_oop33")
            cmd = [
                host_gpp,
                "-std=c++17",
                "-Wall",
                "-Wextra",
                "-Wno-unused-function",
                f"-I{fw_dir / 'tests' / 'mocks'}",
                f"-I{fw_dir}",
                *[str(fw_dir / s) for s in sources],
                "-o",
                str(bin_path),
            ]
            cproc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
            compile_rc, compile_stdout, compile_stderr = cproc.returncode, cproc.stdout, cproc.stderr
            if compile_rc == 0:
                rproc = subprocess.run(
                    [str(bin_path), "--json-out", str(result_json_path)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                )
                run_rc, run_stdout, run_stderr = rproc.returncode, rproc.stdout, rproc.stderr
    else:
        # Dùng Docker để biên dịch C++17 trên Linux mà không cần cài compiler lên Windows host
        image_tag = "aquacare-cpp-host-test:alpine"
        # Kiểm tra image cache sẵn; chỉ build 1 lần nếu chưa tồn tại
        inspect = subprocess.run(["docker", "image", "inspect", image_tag], capture_output=True)
        if inspect.returncode != 0:
            dockerfile = "FROM alpine:3.20\nRUN apk add --no-cache g++\n"
            with tempfile.TemporaryDirectory(prefix="cpp-img-") as tmp:
                (Path(tmp) / "Dockerfile").write_text(dockerfile, encoding="utf-8")
                bproc = subprocess.run(
                    ["docker", "build", "-t", image_tag, tmp],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=300,
                )
                if bproc.returncode != 0:
                    print(f"ERROR building compiler image: {bproc.stderr}", file=sys.stderr)
                    return 2

        ver_proc = subprocess.run(
            ["docker", "run", "--rm", image_tag, "g++", "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        first_ver_line = ver_proc.stdout.splitlines()[0] if ver_proc.stdout else "g++ (alpine:3.20)"
        compiler_env = f"Docker ({image_tag}; {first_ver_line})"

        src_list = " ".join(f"/src/{s}" for s in sources)
        shell_script = (
            "set -e; "
            f"g++ -std=c++17 -Wall -Wextra -Wno-unused-function -I/src/tests/mocks -I/src {src_list} -o /tmp/test_esp32_oop33; "
            "echo '---COMPILE_OK---'; "
            "set +e; "
            "/tmp/test_esp32_oop33 --json-out /out/results.json; "
            "RC=$?; echo \"---TEST_EXIT=$RC---\"; exit $RC"
        )
        dproc = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "-v",
                f"{fw_dir}:/src:ro",
                "-v",
                f"{out_dir}:/out",
                image_tag,
                "sh",
                "-c",
                shell_script,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        if "---COMPILE_OK---" in dproc.stdout:
            compile_rc = 0
            before, after = dproc.stdout.split("---COMPILE_OK---", 1)
            compile_stdout = before.strip()
            run_stdout = after.strip()
            run_stderr = dproc.stderr.strip()
            run_rc = dproc.returncode
        else:
            compile_rc = dproc.returncode or 1
            compile_stdout = dproc.stdout.strip()
            compile_stderr = dproc.stderr.strip()
            run_rc = compile_rc

    finished_at = now_iso()
    duration_sec = round(time.monotonic() - t0, 3)

    parsed_results = {}
    if result_json_path.is_file():
        parsed_results = json.loads(result_json_path.read_text(encoding="utf-8"))

    meta = {
        "compiler_environment": compiler_env,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": duration_sec,
        "compile_returncode": compile_rc,
        "run_returncode": run_rc,
        "sources_compiled": sources,
        "summary": {
            "total": parsed_results.get("total", 0),
            "passed": parsed_results.get("passed", 0),
            "failed": parsed_results.get("failed", 0),
        },
        "tests": parsed_results.get("tests", []),
    }
    (out_dir / "evidence.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    log_text = [
        f"=== ESP32-S3 Host C++ Unit Tests ({started_at} -> {finished_at}, {duration_sec}s) ===",
        f"Compiler: {compiler_env}",
        f"Compile exit code: {compile_rc}",
    ]
    if compile_stdout:
        log_text.append(f"Compile stdout:\n{compile_stdout}")
    if compile_stderr:
        log_text.append(f"Compile stderr:\n{compile_stderr}")
    log_text.append(f"\nRun exit code: {run_rc}")
    if run_stdout:
        log_text.append(f"Run stdout:\n{run_stdout}")
    if run_stderr:
        log_text.append(f"Run stderr:\n{run_stderr}")
    (out_dir / "execution.log").write_text("\n".join(log_text) + "\n", encoding="utf-8")

    print(run_stdout if run_stdout else compile_stderr)
    if compile_rc != 0:
        return 2
    if run_rc != 0:
        return run_rc
    if not parsed_results or parsed_results.get("failed", 0) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
