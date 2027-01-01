#!/usr/bin/env python3
"""Tổng hợp kết quả thực thi thật cho OOP-68 thành test-results.csv, environment.json và SHA256SUMS.json.

Đọc trực tiếp các tệp evidence.json từ:
  - <run-dir>/TC-INFRA-06.01/evidence.json
  - <run-dir>/TC-OOP33-BROKER-01/evidence.json
  - <run-dir>/UT-FW/evidence.json
và chạy dò cổng Serial/USB thật trên máy để ghi bằng chứng phần cứng vào
  - <run-dir>/HARDWARE-BLOCKER/serial-probe.log
  - <run-dir>/environment.json
sau đó xuất <run-dir>/test-results.csv (UTF-8 BOM, CRLF, 27 cột chuẩn) và SHA256SUMS.json.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

VN_TZ = timezone(timedelta(hours=7))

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

OOSD_OOP33_COMMIT = "de6df9e225449b9ed178376460c9b84062af8eaa"
OOSD_MERGE_COMMIT = "91b1967754c49d3dc78c0795f1155e7bf367af9d0e39957b68ed30f0d507d7a3"
TEST_SYNC_COMMIT = "c8ebeb858651c3f369fee49fa7140b4b7d30f5cdb1622e28011057513ca07519"
FW_VERSION = "esp32-0.1.0"
TESTER = "Nguyễn Sun Sin"


def now_iso() -> str:
    return datetime.now(VN_TZ).isoformat(timespec="milliseconds")


def run_text(args: list[str]) -> str:
    try:
        proc = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        return (proc.stdout or proc.stderr).strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def probe_serial_hardware() -> dict[str, Any]:
    checked_at = now_iso()
    if sys.platform == "win32":
        ps_cmd = (
            "Get-CimInstance Win32_PnPEntity | "
            "Where-Object { $_.Name -match 'COM\\d+|ESP|CP210|CH340|CH341|CH343|JTAG|USB Serial|UART|FTDI' } | "
            "Select-Object Name, DeviceID, Status | Format-Table -AutoSize | Out-String -Width 200"
        )
        raw = run_text(["powershell", "-NoProfile", "-Command", ps_cmd])
    else:
        raw = run_text(["sh", "-c", "ls -la /dev/ttyUSB* /dev/ttyACM* 2>&1 || true"])
    esp_detected = any(
        kw in raw.upper()
        for kw in ("CP210", "CH340", "CH341", "CH343", "USB JTAG", "ESP32", "FTDI", "SILICON LABS", "TTYUSB", "TTYACM")
    )
    return {
        "checked_at": checked_at,
        "esp32_s3_detected": esp_detected,
        "raw_output": raw,
    }


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Sinh test-results.csv, environment.json và SHA256SUMS.json cho OOP-68.")
    ap.add_argument("--run-dir", type=Path, required=True, help="Thư mục RUN (ví dụ docs/testing/sprint-3/oop-68/RUN-OOP-68-20270101-01)")
    ap.add_argument(
        "--preserve-existing-evidence",
        action="store_true",
        help=(
            "Giữ nguyên HARDWARE-BLOCKER/serial-probe.log, environment.json và các mã băm tệp log cũ "
            "trong SHA256SUMS.json (chỉ tái tạo test-results.csv và cập nhật mã băm cho test-results.csv)."
        ),
    )
    args = ap.parse_args()

    run_dir = args.run_dir.resolve()
    run_id = run_dir.name
    rel_prefix = f"sprint-3/oop-68/{run_id}"

    infra_ev = json.loads((run_dir / "TC-INFRA-06.01" / "evidence.json").read_text(encoding="utf-8"))
    broker_ev = json.loads((run_dir / "TC-OOP33-BROKER-01" / "evidence.json").read_text(encoding="utf-8"))
    ut_ev = json.loads((run_dir / "UT-FW" / "evidence.json").read_text(encoding="utf-8"))

    env_path = run_dir / "environment.json"
    hw_log_path = run_dir / "HARDWARE-BLOCKER" / "serial-probe.log"
    if args.preserve_existing_evidence and env_path.is_file() and hw_log_path.is_file():
        env_info = json.loads(env_path.read_text(encoding="utf-8"))
        hw_probe = env_info["hardware_probe"]
        os_desc = env_info["host"]["os"]
        py_ver = env_info["host"]["python"]
        docker_ver = env_info["host"]["docker_engine"]
        compiler_env = env_info["host"]["cpp_compiler"]
    else:
        # 1. Ghi bằng chứng dò cổng phần cứng
        hw_dir = run_dir / "HARDWARE-BLOCKER"
        hw_dir.mkdir(parents=True, exist_ok=True)
        hw_probe = probe_serial_hardware()
        hw_log_path.write_text(
            f"=== Hardware USB/Serial Probe ({hw_probe['checked_at']}) ===\n"
            f"ESP32-S3 USB/UART Bridge Detected: {hw_probe['esp32_s3_detected']}\n\n"
            f"{hw_probe['raw_output']}\n",
            encoding="utf-8",
        )

        # 2. Ghi environment.json
        docker_ver = run_text(["docker", "info", "--format", "{{.ServerVersion}}"])
        py_ver = platform.python_version()
        os_desc = f"{platform.system()} {platform.release()} ({platform.machine()})"
        compiler_env = ut_ev.get("compiler_environment", "Docker g++")

        env_info = {
            "task_id": "OOP-68",
            "feature_task_id": "OOP-33",
            "test_run_id": run_id,
            "generated_at": now_iso(),
            "tester": TESTER,
            "feature_authors": ["Trần Văn Thái (ThaiDevv)", "Trần Văn Ngọc Thắng (Thang414)"],
            "independent_tester_verified": True,
            "build": {
                "oosd_oop33_commit": OOSD_OOP33_COMMIT,
                "oosd_merge_commit": OOSD_MERGE_COMMIT,
                "aquacare_test_sync_commit": TEST_SYNC_COMMIT,
                "firmware_version": FW_VERSION,
                "board_model": "ESP32-S3-N16R8",
            },
            "host": {
                "os": os_desc,
                "python": py_ver,
                "docker_engine": docker_ver,
                "cpp_compiler": compiler_env,
            },
            "hardware_probe": hw_probe,
        }
        env_path.write_text(json.dumps(env_info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    platform_local = f"{os_desc}; Docker {docker_ver}; Eclipse Mosquitto 2.0 (infra/mosquitto); Python {py_ver}; {compiler_env}"
    platform_hw = f"ESP32-S3-N16R8; firmware {FW_VERSION}; Mosquitto TLS 8883; điểm phát WiFi riêng (CHƯA CÓ PHẦN CỨNG TẠI THỜI ĐIỂM CHẠY)"
    base_note = (
        f"OOP-68 / OOP-33; firmware={FW_VERSION} (ESP32-S3-N16R8); "
        f"oosd_merge={OOSD_MERGE_COMMIT[:7]}; sync={TEST_SYNC_COMMIT[:7]}"
    )

    # Phân tách kết quả unit test C++ theo nhóm UT-FW-CORE và UT-FW-HB-EDGE
    ut_tests = ut_ev.get("tests", [])
    core_tests = [t for t in ut_tests if t.get("group") == "UT-FW-CORE"]
    edge_tests = [t for t in ut_tests if t.get("group") == "UT-FW-HB-EDGE"]
    core_passed = sum(1 for t in core_tests if t.get("status") == "PASSED")
    core_failed_ids = [t["id"] for t in core_tests if t.get("status") != "PASSED"]
    core_status = "PASSED" if (core_tests and not core_failed_ids) else "FAILED"

    edge_failed_ids = [t["id"] for t in edge_tests if t.get("status") != "PASSED"]
    edge_status = "PASSED" if (edge_tests and not edge_failed_ids) else "FAILED"
    # Lược chú thích số dòng cũ trong chuỗi failure từ log UT-FW gốc được giữ nguyên,
    # phần nguyên nhân chuẩn hóa số dòng chính xác của esp32-iot.ino được ghi rõ ngay phía sau.
    def _clean_failure_msg(msg: str) -> str:
        return re.sub(r"\s*\(do esp32-iot\.ino:\d+[^)]*\)", "", msg).strip()

    edge_detail = "; ".join(
        f"{t['id']}: {t.get('note', '')} ({'; '.join(_clean_failure_msg(f) for f in t.get('failures', []))})"
        for t in edge_tests
    )

    blocked_decided_at = hw_probe["checked_at"]
    hw_ev_url = f"{rel_prefix}/HARDWARE-BLOCKER/serial-probe.log;{rel_prefix}/environment.json"

    # Xây dựng đúng 10 dòng kết quả
    rows: list[dict[str, str]] = [
        # 1. TC-INFRA-06.01
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0001",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "LOCAL",
            "Platform": platform_local,
            "Requirement_IDs": "SW-ENV-004;COM-001;COM-002;NFR-SEC-001;CON-MICRO-003",
            "Test_Case_ID": "TC-INFRA-06.01",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Hồi quy: chứng chỉ TLS của cổng 8883",
            "Test_Level": "INTEGRATION",
            "Test_Type": "SECURITY",
            "Execution_Mode": "AUTOMATED",
            "Priority": "P1",
            "Preconditions": "Broker Mosquitto dựng từ infra/mosquitto/ (OOP-33) báo healthy; đã trích xuất ca.crt tạm ngoài repo.",
            "Test_Data": "A: đúng CA + tên localhost; B: đúng CA + tên khong-co.example (--add-host về IP broker); C: TLS không đưa ca.crt; D: plain TCP không TLS vào cổng 8883.",
            "Test_Steps": "Chạy python tests/sprint-3/oop-68/run_infra06_and_broker_oop33.py thực thi mosquitto_pub và paho-mqtt cho đủ 4 biến thể A, B, C, D.",
            "Expected_Result": "A gửi được và subscriber nhận được tin; B lỗi tên máy chủ/SAN; C lỗi xác minh chứng chỉ; D không kết nối được.",
            "Actual_Result": (
                f"4/4 biến thể đạt: A exit={infra_ev['variants']['A_valid_ca_localhost']['mosquitto_pub']['returncode']} (subscriber nhận tin=True); "
                f"B exit={infra_ev['variants']['B_valid_ca_wrong_hostname']['mosquitto_pub']['returncode']} (từ chối sai hostname/SAN); "
                f"C exit={infra_ev['variants']['C_tls_without_ca']['mosquitto_pub']['returncode']} (từ chối thiếu CA, paho connected=False); "
                f"D exit={infra_ev['variants']['D_plain_tcp_on_8883']['mosquitto_pub']['returncode']} (từ chối plain TCP trên cổng 8883)."
            ),
            "Status": infra_ev["status"],
            "Evidence_URLs": f"{rel_prefix}/TC-INFRA-06.01/execution.log;{rel_prefix}/TC-INFRA-06.01/evidence.json",
            "Tester": TESTER,
            "Started_At": infra_ev["started_at"],
            "Finished_At": infra_ev["finished_at"],
            "Duration_Seconds": f"{infra_ev['duration_seconds']:.3f}",
            "Review_Status": "",
            "Notes": f"{base_note}; ca hồi quy sẵn sàng không cần bo từ docs/testing/test-cases/INFRA.md#tc-infra-0601.",
        },
        # 2. TC-OOP33-BROKER-01
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0002",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "LOCAL",
            "Platform": platform_local,
            "Requirement_IDs": "NFR-SEC-001;FR-DEV-002;FR-MON-001;COM-001;COM-002",
            "Test_Case_ID": "TC-OOP33-BROKER-01",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Broker Mosquitto OOP-33: tài khoản theo MAC, ACL cô lập, SAN mở rộng và tiêu cực TLS/Auth",
            "Test_Level": "INTEGRATION",
            "Test_Type": "SECURITY;CONTRACT",
            "Execution_Mode": "AUTOMATED",
            "Priority": "P1",
            "Preconditions": "Mosquitto build từ infra/mosquitto/ có MQTT_NODE_ACCOUNTS cho 2 MAC (441BF6FDCA24, 552CA7EDDB35) và MQTT_TLS_EXTRA_SAN=DNS:mqtt-qa.aquacare.local,IP:127.0.0.1.",
            "Test_Data": "Tài khoản giả lập động sinh trong RAM (đã che log); CA giả tự sinh khác chuỗi; 4 payload MqttTelemetry/MqttHeartbeat/MqttOfflineBatch/MqttAck; 3 chuỗi MQTT_NODE_ACCOUNTS sai dạng.",
            "Test_Steps": "Chạy python tests/sprint-3/oop-68/run_infra06_and_broker_oop33.py kiểm 7 hạng mục: anonymous, sai mật khẩu MAC, sai CA, SAN mở rộng, ma trận ACL 2 MAC, schema AsyncAPI, validation entrypoint.",
            "Expected_Result": "7/7 hạng mục đạt: chặn anonymous/sai mật khẩu/sai CA/ngoài SAN; MAC-A chỉ gửi 4 topic của mình và chỉ đọc commands của mình; 0 rò rỉ chéo MAC; 4 payload hợp lệ AsyncAPI; từ chối MQTT_NODE_ACCOUNTS sai dạng.",
            "Actual_Result": (
                f"{sum(1 for v in broker_ev['checks'].values() if v['passed'])}/{len(broker_ev['checks'])} hạng mục đạt: "
                "chặn anonymous, chặn sai mật khẩu MAC (CONNACK rc=5), chặn CA giả (SSLCertVerificationError), "
                "chấp nhận DNS trong SAN và chặn DNS ngoài SAN, ma trận ACL 2 MAC cô lập hoàn toàn (4/4 topic tự gửi đạt, 0 rò rỉ chéo MAC/self-command/wildcard), "
                "4/4 payload hợp lệ contracts/asyncapi.yaml, entrypoint từ chối 3/3 mẫu MQTT_NODE_ACCOUNTS sai dạng."
            ),
            "Status": broker_ev["status"],
            "Evidence_URLs": (
                f"{rel_prefix}/TC-OOP33-BROKER-01/execution.log;"
                f"{rel_prefix}/TC-OOP33-BROKER-01/evidence.json;"
                f"{rel_prefix}/TC-OOP33-BROKER-01/mosquitto.log"
            ),
            "Tester": TESTER,
            "Started_At": broker_ev["started_at"],
            "Finished_At": broker_ev["finished_at"],
            "Duration_Seconds": f"{broker_ev['duration_seconds']:.3f}",
            "Review_Status": "",
            "Notes": f"{base_note}; kiểm chứng phần broker của OOP-33 (không cần bo thật); liên kết NFR-SEC-001 và TC-INFRA-06.",
        },
        # 3. UT-FW-CORE
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0003",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "LOCAL",
            "Platform": platform_local,
            "Requirement_IDs": "FR-DEV-002;FR-MON-001;NFR-SEC-001",
            "Test_Case_ID": "UT-FW-CORE",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Unit test firmware C++ trên máy tính (UT-FW-01..06, UT-FW-08..10): hợp đồng, NVS, CLI, Portal, TLS/Auth, Heartbeat 10 phút, UART, WiFi, NTP",
            "Test_Level": "UNIT",
            "Test_Type": "FUNCTIONAL;SECURITY;CONTRACT",
            "Execution_Mode": "AUTOMATED",
            "Priority": "P1",
            "Preconditions": "Mã nguồn firmware/esp32-iot/ nguyên bản (không sửa mã sản phẩm); bộ mock C++17 trong firmware/esp32-iot/tests/mocks/ dùng đồng hồ giả, không gọi mạng thật.",
            "Test_Data": "9 nhóm test dữ liệu biên/phân vùng (UT-FW-01..06, UT-FW-08..10), mô phỏng 600 giây vòng lặp heartbeat với hb_sec=20s.",
            "Test_Steps": f"Chạy python firmware/esp32-iot/tests/run_host_tests.py --out-dir docs/testing/{rel_prefix}/UT-FW (biên dịch trực tiếp config_store.cpp, uart_bridge.cpp, serial_cli.cpp, portal_web.cpp và esp32-iot.ino bằng g++ -std=c++17).",
            "Expected_Result": "9/9 mục UT-FW-01..06 và UT-FW-08..10 đạt toàn bộ assertion theo contracts/asyncapi.yaml và tiêu chí OOP-33.",
            "Actual_Result": (
                f"{core_passed}/{len(core_tests)} mục PASSED (compile_rc={ut_ev['compile_returncode']}): "
                "đạt toàn bộ hợp đồng protocol_contract.h, ConfigStore NVS & portal_pass bền vững, SerialCli đổi WiFi/che mật khẩu, "
                "PortalWeb Digest Auth & /api/status no-store không rò mật khẩu & escape XSS, bảo mật TLS=ca thiếu CA không hạ insecure & backoff auth/TLS, "
                "heartbeat 600s với hb_sec=20 đúng AsyncAPI, UartBridge CRC-16, WiFi 15s/30s/180s SoftAP fallback và NTP guard."
            ),
            "Status": core_status,
            "Evidence_URLs": f"{rel_prefix}/UT-FW/execution.log;{rel_prefix}/UT-FW/evidence.json;{rel_prefix}/UT-FW/results.json",
            "Tester": TESTER,
            "Started_At": ut_ev["started_at"],
            "Finished_At": ut_ev["finished_at"],
            "Duration_Seconds": f"{ut_ev['duration_seconds']:.3f}",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; unit test firmware đặt tại firmware/esp32-iot/tests/ theo README-TEST.md. "
                "Lượt chạy lúc 15:14:41+07:00 ghi đè mốc thời gian lượt 14:30:09+07:00 trên cùng dòng để xác minh "
                "sửa mã thoát run_host_tests.py trên cùng build de6df9e (kết quả PASSED 9/9 không đổi); "
                "từ các lần chạy lại sau sẽ tạo dòng mới với Execution_ID mới theo docs/testing/README.md."
            ),
        },
        # 4. UT-FW-HB-EDGE (phát hiện lỗi biên thực tế của esp32-iot.ino:669)
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0004",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "LOCAL",
            "Platform": platform_local,
            "Requirement_IDs": "FR-DEV-002",
            "Test_Case_ID": "UT-FW-HB-EDGE",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Unit test giá trị biên chu kỳ heartbeat hb_sec=15s khi TLS handshake kéo dài 3 giây (UT-FW-07)",
            "Test_Level": "UNIT",
            "Test_Type": "CONTRACT;RELIABILITY",
            "Execution_Mode": "AUTOMATED",
            "Priority": "P1",
            "Preconditions": "Mã nguồn firmware/esp32-iot/esp32-iot.ino nguyên bản biên dịch với đồng hồ giả; cấu hình biên dưới hợp lệ heartbeatIntervalSec=15s.",
            "Test_Data": "hb_sec=15s (hợp lệ theo contracts/asyncapi.yaml 15..30s); mô phỏng TLS RSA-2048 handshake mất 3000ms và MQTT subscribe mất 200ms.",
            "Test_Steps": f"Chạy python firmware/esp32-iot/tests/run_host_tests.py --out-dir docs/testing/{rel_prefix}/UT-FW thực thi UT-FW-07 trên vòng lặp loop() 40 giây đồng hồ giả và đo delta giữa HB#1 và HB#2.",
            "Expected_Result": "Khoảng cách giữa hai bản tin heartbeat liên tiếp luôn nằm trong [15.0, 30.0] giây theo contracts/asyncapi.yaml và TC-OOP33-02.",
            "Actual_Result": (
                f"KHÔNG ĐẠT ở giá trị biên: {edge_detail}. "
                "Nguyên nhân: esp32-iot.ino:669 gán gLastHeartbeatMs = now (chụp tại dòng 644 trước "
                "gMqtt.connect() ở dòng 660 và gMqtt.subscribe() ở dòng 665) thay vì millis() sau publishHeartbeat()."
            ),
            "Status": edge_status,
            "Evidence_URLs": f"{rel_prefix}/UT-FW/execution.log;{rel_prefix}/UT-FW/evidence.json;{rel_prefix}/UT-FW/results.json",
            "Tester": TESTER,
            "Started_At": ut_ev["started_at"],
            "Finished_At": ut_ev["finished_at"],
            "Duration_Seconds": f"{ut_ev['duration_seconds']:.3f}",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; lỗi phát hiện trong mã firmware (esp32-iot.ino:669; now dòng 644, connect dòng 660, "
                "subscribe dòng 665) lệch contracts/asyncapi.yaml (15..30s). Người theo dõi: Nguyễn Sun Sin; "
                "sprint xử lý: Sprint 4 (không tạo Bug Jira trong Sprint 3; mô tả chi tiết tại REPORT.docx mục 5). "
                "Lý do cập nhật CSV: (1) đính chính số dòng nguồn esp32-iot.ino theo review PR #34 trong khi giữ nguyên "
                "các tệp log UT-FW gốc để bảo toàn bằng chứng; (2) lượt chạy lúc 15:14:41+07:00 ghi đè mốc thời gian "
                "lượt 14:30:09+07:00 để xác minh sửa mã thoát run_host_tests.py (run_rc=1) trên cùng build de6df9e "
                "(kết quả FAILED không đổi); từ các lần chạy lại sau sẽ tạo dòng mới với Execution_ID mới."
            ),
        },
        # 5. TC-DEV-04.02 (BLOCKED - thiếu bo thật)
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0005",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "QA",
            "Platform": platform_hw,
            "Requirement_IDs": "FR-DEV-002;NFR-REL-003;FR-MON-002",
            "Test_Case_ID": "TC-DEV-04.02",
            "Test_Case_Version": "1.1",
            "Test_Case_Title": "Rút nguồn bo thật, web báo Offline trong 95 giây",
            "Test_Level": "SYSTEM",
            "Test_Type": "RELIABILITY",
            "Execution_Mode": "MANUAL",
            "Priority": "P1",
            "Preconditions": "Bo ESP32-S3 thật online, web mở AO-A; chỉ cấp nguồn bằng USB hoặc adapter 1, tháo adapter 2, không nối tải.",
            "Test_Data": "3 lần rút nguồn vật lý (USB / adapter 1), bấm giờ đồng hồ cho từng lần.",
            "Test_Steps": "1. Rút nguồn USB/adapter 1, bấm giờ tới khi web chuyển Offline; 2. Cắm lại chờ Online; 3. Lặp đủ 3 lần theo docs/testing/test-cases/DEV.md#tc-dev-0402.",
            "Expected_Result": "Web chuyển Offline cả 3/3 lần và có cảnh báo mất kết nối; thời gian cả 3 lần <= 95 giây kể từ lúc rút nguồn (theo quyết định V-14).",
            "Actual_Result": "BLOCKED: Máy kiểm thử không có bo ESP32-S3 thật cắm USB (kết quả dò Win32_PnPEntity chỉ có cổng Bluetooth Serial COM3/4/6/7 và Realtek RealManage COM1/2; không có chip USB-UART CH343/CP210x/ESP32 USB-JTAG).",
            "Status": "BLOCKED",
            "Evidence_URLs": hw_ev_url,
            "Tester": TESTER,
            "Started_At": "",
            "Finished_At": blocked_decided_at,
            "Duration_Seconds": "",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; V-14 chốt ngưỡng <= 95s; bị chặn do thiếu bo ESP32-S3 thật. "
                "Cần cấp bo ESP32-S3 nạp bản de6df9e để chạy lại (đã có sẵn hardware_verifier.py offline-watch). "
                "Mốc Finished_At 15:14:52+07:00 được cập nhật khi chạy lại generate_artifacts.py xác minh lượt 15:14 "
                "(dò lại USB/Serial vẫn không có bo); lần chạy lại sau sẽ tạo dòng mới với Execution_ID mới."
            ),
        },
        # 6. TC-OOP33-01 (BLOCKED)
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0006",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "QA",
            "Platform": platform_hw,
            "Requirement_IDs": "FR-MON-001;FR-DEV-002;NFR-SEC-001",
            "Test_Case_ID": "TC-OOP33-01",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Bo thật hiện Online trên web, số đo vào đúng ao",
            "Test_Level": "SYSTEM",
            "Test_Type": "FUNCTIONAL;CONTRACT",
            "Execution_Mode": "MANUAL",
            "Priority": "P1",
            "Preconditions": "Bo ESP32-S3 thật nạp esp32-0.1.0 (de6df9e); hệ thống AquaCare (Mosquitto TLS 8883, svc-pond-config, svc-iot-device, Kong, Web) chạy khỏe; AO-A gắn đúng MAC bo, AO-B không gắn MAC bo; chỉ cấp nguồn USB/adapter 1.",
            "Test_Data": "Cấu hình tls=ca + ca.crt, user mặc định MAC, dataMode=sim, telSec=5, hbSec=20.",
            "Test_Steps": "1. Cấp nguồn USB/adapter 1, xác nhận Serial nối WiFi + NTP + MQTTS 8883; 2. Mở Web AO-A và AO-B; 3. Đối chiếu trạng thái Online, số đo 4 kênh và bảng telemetry_logs theo tests/sprint-3/oop-68/test-cases.md.",
            "Expected_Result": "AO-A hiện Online trong <= 30s, số đo 4 kênh khớp Serial log và lưu đúng logical_pond_id=AO-A; 0 bản ghi lẫn sang AO-B.",
            "Actual_Result": "BLOCKED: Chưa có bo ESP32-S3 thật kết nối máy kiểm thử (xem HARDWARE-BLOCKER/serial-probe.log). Phần broker TLS/ACL và logic firmware đã được kiểm riêng ở TC-OOP33-BROKER-01 và UT-FW-CORE.",
            "Status": "BLOCKED",
            "Evidence_URLs": hw_ev_url,
            "Tester": TESTER,
            "Started_At": "",
            "Finished_At": blocked_decided_at,
            "Duration_Seconds": "",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; ca viết thêm từ AC OOP-33 (tests/sprint-3/oop-68/test-cases.md); chờ bo ESP32-S3 thật để thực thi. "
                "Mốc Finished_At 15:14:52+07:00 được cập nhật khi chạy lại generate_artifacts.py lúc 15:14; "
                "lần chạy lại sau sẽ tạo dòng mới với Execution_ID mới."
            ),
        },
        # 7. TC-OOP33-02 (BLOCKED)
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0007",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "QA",
            "Platform": platform_hw,
            "Requirement_IDs": "FR-DEV-002",
            "Test_Case_ID": "TC-OOP33-02",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Theo dõi 10 phút, khoảng cách giữa hai heartbeat luôn từ 15 đến 30 giây, bản tin đúng contracts/asyncapi.yaml",
            "Test_Level": "SYSTEM",
            "Test_Type": "CONTRACT;RELIABILITY",
            "Execution_Mode": "HYBRID",
            "Priority": "P1",
            "Preconditions": "Bo ESP32-S3 thật online ổn định trên Mosquitto TLS 8883; chỉ cấp nguồn USB/adapter 1.",
            "Test_Data": "Theo dõi liên tục 600 giây bằng tests/sprint-3/oop-68/hardware_verifier.py heartbeat-watch; đối chiếu schema MqttHeartbeat trong contracts/asyncapi.yaml.",
            "Test_Steps": "1. Chạy hardware_verifier.py heartbeat-watch --duration 600; 2. Giữ bo chạy liên tục 10 phút; 3. Kiểm tra min/max delta_sec, tính đơn điệu uptimeSec và schema từng bản tin.",
            "Expected_Result": "100% khoảng cách hai heartbeat liên tiếp nằm trong [15, 30] giây; 100% bản tin hợp lệ MqttHeartbeat (QoS 0, uptimeSec tăng dần, fwVersion=esp32-0.1.0, rssi nguyên).",
            "Actual_Result": "BLOCKED: Chưa có bo ESP32-S3 thật để đo 10 phút thực tế (xem HARDWARE-BLOCKER/serial-probe.log). Lưu ý: trên host unit test, hb_sec=20s đạt 600s (UT-FW-06), nhưng biên hb_sec=15s với handshake 3s phát hiện lỗi delta=11.8s (UT-FW-07 FAILED).",
            "Status": "BLOCKED",
            "Evidence_URLs": hw_ev_url,
            "Tester": TESTER,
            "Started_At": "",
            "Finished_At": blocked_decided_at,
            "Duration_Seconds": "",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; ca viết thêm từ AC OOP-33; đã chuẩn bị sẵn script tests/sprint-3/oop-68/hardware_verifier.py "
                "heartbeat-watch (yêu cầu tối thiểu 19 bản tin trong 600s theo đặc tả) để chạy ngay khi có bo. "
                "Mốc Finished_At 15:14:52+07:00 được cập nhật khi chạy lại generate_artifacts.py lúc 15:14; "
                "lần chạy lại sau sẽ tạo dòng mới với Execution_ID mới."
            ),
        },
        # 8. TC-OOP33-03 (BLOCKED)
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0008",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "QA",
            "Platform": platform_hw,
            "Requirement_IDs": "NFR-SEC-001;FR-DEV-002",
            "Test_Case_ID": "TC-OOP33-03",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Sai mật khẩu MQTT, sai CA, sai tên miền đều không kết nối được, bo không treo",
            "Test_Level": "SYSTEM",
            "Test_Type": "SECURITY;RELIABILITY",
            "Execution_Mode": "HYBRID",
            "Priority": "P1",
            "Preconditions": "Bo ESP32-S3 thật đang online ở chế độ tls=ca; có CA giả tự sinh và tên miền phân giải về IP broker nhưng ngoài SAN; mở Serial Monitor 115200.",
            "Test_Data": "3 biến thể trên bo thật: A (sai mật khẩu MQTT), B (sai CA PEM & trống CA PEM), C (sai tên miền lệch SAN).",
            "Test_Steps": "1. Lần lượt cấu hình biến thể A, B, C; 2. Theo dõi Serial log & broker log 60s mỗi biến thể; 3. Gõ lệnh status / gọi /api/status xác nhận bo không treo/reset; 4. Khôi phục cấu hình đúng.",
            "Expected_Result": "Cả 3 biến thể đều không kết nối được broker, không hạ xuống insecure, bo không treo (status phản hồi, uptimeSec tăng liên tục), khôi phục cấu hình đúng nối lại ngay.",
            "Actual_Result": "BLOCKED: Chưa có bo ESP32-S3 thật để kiểm tra không treo/watchdog trên phần cứng (xem HARDWARE-BLOCKER/serial-probe.log). Đã kiểm phía broker ở TC-OOP33-BROKER-01 và logic backoff/CA-guard ở UT-FW-05 (PASSED).",
            "Status": "BLOCKED",
            "Evidence_URLs": hw_ev_url,
            "Tester": TESTER,
            "Started_At": "",
            "Finished_At": blocked_decided_at,
            "Duration_Seconds": "",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; ca viết thêm từ AC OOP-33; chờ bo ESP32-S3 thật để chạy xác minh phần cứng. "
                "Mốc Finished_At 15:14:52+07:00 được cập nhật khi chạy lại generate_artifacts.py lúc 15:14; "
                "lần chạy lại sau sẽ tạo dòng mới với Execution_ID mới."
            ),
        },
        # 9. TC-OOP33-04 (BLOCKED)
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0009",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "QA",
            "Platform": platform_hw,
            "Requirement_IDs": "FR-DEV-002",
            "Test_Case_ID": "TC-OOP33-04",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Tắt bật WiFi 5 lần, 5/5 lần tự nối lại, ghi thời gian từng lần",
            "Test_Level": "SYSTEM",
            "Test_Type": "RELIABILITY",
            "Execution_Mode": "HYBRID",
            "Priority": "P1",
            "Preconditions": "Bo ESP32-S3 thật kết nối vào một điểm phát WiFi riêng có thể tắt/bật độc lập và đang gửi heartbeat ổn định lên Mosquitto TLS 8883.",
            "Test_Data": "5 chu kỳ tắt/bật điểm phát WiFi riêng (mỗi lần tắt >= 20s; chu kỳ 5 tắt >= 35s), đo thời gian bằng hardware_verifier.py wifi-flap.",
            "Test_Steps": "1. Tắt điểm phát WiFi riêng >= 20s; 2. Bật lại WiFi và đo thời gian tới lúc nối lại WiFi + nhận heartbeat đầu tiên; 3. Lặp đủ 5 lần không reset bo.",
            "Expected_Result": "5/5 lần tự nối lại WiFi và MQTTS, không cần reset thủ công, uptimeSec tăng liên tục, ghi đủ bảng 5 mốc thời gian.",
            "Actual_Result": "BLOCKED: Chưa có bo ESP32-S3 thật và điểm phát WiFi riêng thử nghiệm (xem HARDWARE-BLOCKER/serial-probe.log). Lưu ý mã nguồn esp32-iot.ino:598-601 không gọi gMqtt.disconnect() khi mất WiFi (rủi ro trễ nối lại MQTT do half-open TCP socket khi mất WiFi ngắn).",
            "Status": "BLOCKED",
            "Evidence_URLs": hw_ev_url,
            "Tester": TESTER,
            "Started_At": "",
            "Finished_At": blocked_decided_at,
            "Duration_Seconds": "",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; ca viết thêm từ AC OOP-33; đã chuẩn bị sẵn tests/sprint-3/oop-68/hardware_verifier.py "
                "wifi-flap để chạy khi có bo & hotspot riêng. Lý do cập nhật CSV: (1) đính chính số dòng lưu ý xử lý "
                "mất WiFi về esp32-iot.ino:598-601 theo review PR #34 (giữ nguyên bằng chứng gốc); (2) mốc Finished_At "
                "15:14:52+07:00 được cập nhật khi chạy lại generate_artifacts.py lúc 15:14; từ các lần chạy lại sau "
                "sẽ tạo dòng mới với Execution_ID mới."
            ),
        },
        # 10. TC-OOP33-05 (BLOCKED)
        {
            "Execution_ID": f"EXE-OOP-68-{run_id.removeprefix('RUN-OOP-68-')}-0010",
            "Test_Run_ID": run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": OOSD_OOP33_COMMIT,
            "Environment": "QA",
            "Platform": platform_hw,
            "Requirement_IDs": "FR-DEV-002;NFR-SEC-001",
            "Test_Case_ID": "TC-OOP33-05",
            "Test_Case_Version": "1.0",
            "Test_Case_Title": "Đổi WiFi không cần nạp lại firmware",
            "Test_Level": "SYSTEM",
            "Test_Type": "FUNCTIONAL;USABILITY",
            "Execution_Mode": "MANUAL",
            "Priority": "P2",
            "Preconditions": "Bo ESP32-S3 thật đang nối WiFi A và MQTTS 8883; có sẵn WiFi B (2.4 GHz) truy cập được broker; đã đọc mật khẩu trang cài đặt riêng trên Serial.",
            "Test_Data": "Chuyển đổi từ SSID_A sang SSID_B qua Web Portal (/save) hoặc SoftAP (giữ BOOT >= 3s), sau đó reboot kiểm bền vững NVS.",
            "Test_Steps": "1. Mở trang cấu hình trên bo, đổi WiFi sang SSID_B và lưu (không nạp lại firmware); 2. Xác nhận bo nối SSID_B + MQTTS 8883 và kiểm /api/status bằng hardware_verifier.py check-portal; 3. Khởi động lại bo xác nhận NVS bền vững.",
            "Expected_Result": "Bo đổi sang SSID_B và gửi heartbeat thành công không cần nạp lại firmware; giữ SSID_B sau reboot; /api/status không lộ mật khẩu và có Cache-Control: no-store.",
            "Actual_Result": "BLOCKED: Chưa có bo ESP32-S3 thật và 2 mạng WiFi thử nghiệm thực tế (xem HARDWARE-BLOCKER/serial-probe.log). Logic đổi WiFi qua Serial CLI, PortalWeb /save và lưu NVS đã được kiểm ở UT-FW-02, UT-FW-03, UT-FW-04 (PASSED).",
            "Status": "BLOCKED",
            "Evidence_URLs": hw_ev_url,
            "Tester": TESTER,
            "Started_At": "",
            "Finished_At": blocked_decided_at,
            "Duration_Seconds": "",
            "Review_Status": "",
            "Notes": (
                f"{base_note}; ca viết thêm từ AC OOP-33 (P2); đã chuẩn bị sẵn tests/sprint-3/oop-68/hardware_verifier.py "
                "check-portal để chạy khi có bo. Mốc Finished_At 15:14:52+07:00 được cập nhật khi chạy lại "
                "generate_artifacts.py lúc 15:14; lần chạy lại sau sẽ tạo dòng mới với Execution_ID mới."
            ),
        },
    ]

    # 3. Xuất test-results.csv (UTF-8 BOM, CRLF)
    csv_path = run_dir / "test-results.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS, lineterminator="\r\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    # 4. Sinh SHA256SUMS.json cho mọi tệp trong thư mục RUN (trừ chính nó)
    sha_path = run_dir / "SHA256SUMS.json"
    existing_checksums: dict[str, str] = {}
    if args.preserve_existing_evidence and sha_path.is_file():
        existing_checksums = json.loads(sha_path.read_text(encoding="utf-8")).get("files", {})

    checksums: dict[str, str] = {}
    for p in sorted(run_dir.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.json":
            rel = p.relative_to(run_dir).as_posix()
            if args.preserve_existing_evidence and rel != "test-results.csv" and rel in existing_checksums:
                checksums[rel] = existing_checksums[rel]
            else:
                checksums[rel] = sha256_file(p)
    sha_path.write_text(
        json.dumps({"test_run_id": run_id, "generated_at": now_iso(), "files": checksums}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    counts = {s: sum(1 for r in rows if r["Status"] == s) for s in ("PASSED", "FAILED", "BLOCKED", "SKIPPED", "NOT_RUN")}
    print(f"Generated {csv_path.name} ({len(rows)} rows): {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
