"""Runner tổng hợp thực thi và xuất hồ sơ bằng chứng cho kiểm chứng OOP-6 (OOP-16).

Ví dụ chạy local:
    python tests/sprint-1/oop-16/run_oop06_verification.py \
        --source /path/to/oop6-src \
        --sha 24c3c85f2a94a2dadda234cf0f8cc1ab16273abb763f088ddeb2077112c47002 \
        --evidence docs/testing/sprint-1/oop-16/RUN-20261217-01 \
        --run-id RUN-20261217-01 \
        --tester "Nguyễn Sun Sin" \
        --environment LOCAL \
        --append-shared-csv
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

import paho.mqtt

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_oop6_simulator_acl as suite_mod  # noqa: E402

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
    "deploy/docker-compose.yml",
    "deploy/mosquitto/mosquitto.conf",
    "deploy/mosquitto/acl",
    "deploy/mosquitto/passwd",
    "tools/node-simulator/simulator.py",
    "tools/node-simulator/requirements.txt",
    "tools/node-simulator/README.md",
    "contracts/asyncapi.yaml",
]

CASE_ORDER: list[dict[str, str]] = [
    {
        "id": "TC-OOP6-01",
        "method": "test_01_mosquitto_startup_loopback_selinux_perms_and_add_user",
        "title": "Khởi chạy Mosquitto, bind loopback, quyền tệp (SELinux) và thêm tài khoản",
        "reqs": "NFR-SEC-001",
        "level": "SYSTEM",
        "type": "SECURITY;CONFIGURATION",
        "priority": "P1",
        "data": "deploy/docker-compose.yml (eclipse-mosquitto:2.0.20); tài khoản dev thêm mới C1C2C3D4E5F6 (mật khẩu giả lập trong test)",
        "expected": "Container chạy ổn định với :ro,z trên Linux SELinux; cổng chỉ bind 127.0.0.1:1883 (không 0.0.0.0); allow_anonymous false; /mosquitto/config/{acl,passwd} có quyền 0700 thuộc mosquitto:mosquitto; thêm tài khoản mới bằng mosquitto_passwd -b với -v ./mosquitto:/work:z, restart broker và đăng nhập thành công",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP6-02A",
        "method": "test_02a_reject_anonymous_mqtt",
        "title": "Từ chối kết nối MQTT Anonymous (không username/password)",
        "reqs": "NFR-SEC-001",
        "level": "INTEGRATION",
        "type": "SECURITY",
        "priority": "P1",
        "data": "Client MQTT 5 không kèm username/password kết nối 127.0.0.1:1883",
        "expected": "Mosquitto từ chối kết nối anonymous (MQTT 5 CONNACK lỗi xác thực/ủy quyền 134/135)",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP6-02B",
        "method": "test_02b_reject_wrong_password_and_unknown_user",
        "title": "Từ chối sai mật khẩu và username không tồn tại (simulator thoát mã 1)",
        "reqs": "NFR-SEC-001",
        "level": "INTEGRATION",
        "type": "SECURITY;NEGATIVE",
        "priority": "P1",
        "data": "A1B2C3D4E5F6 + mật khẩu sai; username không tồn tại FFFFFFFFFFFF",
        "expected": "Broker trả mã MQTT 5 CONNACK 134/135; simulator dừng hẳn (không lặp reconnect vô hạn) và thoát mã 1",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP6-03A",
        "method": "test_03a_acl_deny_cross_mac_publish",
        "title": "ACL chặn tài khoản bo mạch B1B2C3D4E5F6 publish vào topic của A1B2C3D4E5F6",
        "reqs": "COM-002;CON-MICRO-003;NFR-SEC-001",
        "level": "INTEGRATION",
        "type": "SECURITY;FUNCTIONAL",
        "priority": "P1",
        "data": "--mac A1B2C3D4E5F6 --username B1B2C3D4E5F6 --count 1 (tài khoản dev)",
        "expected": "Mosquitto ghi log Denied PUBLISH; PUBACK trả Not authorized; subscriber nhận 0 bản tin; simulator log broker xác nhận 0, broker từ chối 1 và thoát mã 2",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP6-03B",
        "method": "test_03b_acl_node_cannot_publish_commands_or_subscribe_other_mac",
        "title": "ACL chặn bo mạch publish vào commands và subscribe topic của MAC khác",
        "reqs": "COM-002;CON-MICRO-003;NFR-SEC-001",
        "level": "INTEGRATION",
        "type": "SECURITY",
        "priority": "P1",
        "data": "Tài khoản dev A1B2C3D4E5F6 publish aquacare/nodes/A1B2C3D4E5F6/commands và subscribe aquacare/nodes/B1B2C3D4E5F6/{commands,telemetry}",
        "expected": "Publish vào commands trả PUBACK Not authorized (135); subscribe topic MAC khác bị chặn (SUBACK 135) và nhận 0 bản tin rò rỉ",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP6-03C",
        "method": "test_03c_acl_svc_iot_device_permissions_and_command_isolation",
        "title": "Quyền svc-iot-device subscribe wildcard 4 kênh và cô lập kênh commands theo MAC",
        "reqs": "COM-002;CON-MICRO-003;NFR-SEC-001",
        "level": "INTEGRATION",
        "type": "SECURITY;FUNCTIONAL",
        "priority": "P1",
        "data": "Tài khoản dev svc-iot-device, A1B2C3D4E5F6, B1B2C3D4E5F6; lệnh RELAY gửi tới A1B2C3D4E5F6",
        "expected": "svc-iot-device subscribe được +/telemetry, +/heartbeat, +/ack, +/offline-sync và publish được vào aquacare/nodes/A1B2C3D4E5F6/commands; chỉ A1B2C3D4E5F6 nhận lệnh, B1B2C3D4E5F6 nhận 0 bản tin",
        "srs_ref": "TC-NFR-05",
    },
    {
        "id": "TC-OOP6-04A",
        "method": "test_04a_mqtt_telemetry_contract_100_messages",
        "title": "Hợp đồng MqttTelemetry (QoS 1) với --count 100 --interval 0.1",
        "reqs": "COM-001;NFR-MAINT-002",
        "level": "INTEGRATION",
        "type": "CONTRACT;FUNCTIONAL",
        "priority": "P1",
        "data": "--mac A1B2C3D4E5F6 --count 100 --interval 0.1; schema MqttTelemetry trong contracts/asyncapi.yaml",
        "expected": "100/100 bản tin xác nhận, thoát mã 0; subscriber nhận đủ 100 bản tin QoS=1 trên aquacare/nodes/A1B2C3D4E5F6/telemetry khớp MqttTelemetry (seq nguyên tăng liên tiếp, recordedAt ISO-8601 UTC kết thúc Z, readings đủ PH/TDS/TEMP/LEVEL hữu hạn trong dải vật lý)",
        "srs_ref": "TC-NFR-15",
    },
    {
        "id": "TC-OOP6-04B",
        "method": "test_04b_mqtt_heartbeat_contract_15s",
        "title": "Hợp đồng MqttHeartbeat (QoS 0) với --heartbeat 15",
        "reqs": "COM-001;NFR-MAINT-002",
        "level": "INTEGRATION",
        "type": "CONTRACT;FUNCTIONAL",
        "priority": "P1",
        "data": "--mac A1B2C3D4E5F6 --heartbeat 15 --interval 5; schema MqttHeartbeat trong contracts/asyncapi.yaml",
        "expected": "Nhận tối thiểu 2 bản tin QoS=0 trên aquacare/nodes/A1B2C3D4E5F6/heartbeat, giãn cách ~15s (±1s), khớp MqttHeartbeat (uptimeSec int tăng dần, fwVersion='sim-0.1.0', rssi int trong [-75, -45])",
        "srs_ref": "TC-NFR-15",
    },
    {
        "id": "TC-OOP6-05A",
        "method": "test_05a_force_sensor_values",
        "title": "Ép giá trị cảm biến (--ph 5.5 đơn lẻ và kết hợp 4 kênh)",
        "reqs": "COM-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "priority": "P2",
        "data": "Lượt 1: --ph 5.5 --count 10 --interval 0.1; Lượt 2: --ph 5.5 --tds 1200 --temp 35.5 --level 25.0 --count 5 --interval 0.1",
        "expected": "100% mẫu telemetry mang đúng giá trị ép; các kênh không ép vẫn dao động hợp lệ trong dải vật lý",
        "srs_ref": "COM-001",
    },
    {
        "id": "TC-OOP6-05B",
        "method": "test_05b_mac_normalization_and_validation",
        "title": "Chuẩn hóa MAC chữ thường / dấu : hoặc - và từ chối MAC sai định dạng",
        "reqs": "COM-001",
        "level": "COMPONENT",
        "type": "FUNCTIONAL;NEGATIVE",
        "priority": "P2",
        "data": "Hợp lệ: a1b2c3d4e5f6, a1:b2:c3:d4:e5:f6, A1-B2-C3-D4-E5-F6, a1-b2:c3-d4:e5-f6; Không hợp lệ: 12345, ZZZZZZZZZZZZ, A1B2C3D4E5F600, '', A1B2C3D4E5G6",
        "expected": "Chuẩn hóa về ^[0-9A-F]{12}$ và publish đúng topic; từ chối MAC sai định dạng với mã thoát 2",
        "srs_ref": "COM-001",
    },
    {
        "id": "TC-OOP6-05C",
        "method": "test_05c_cli_boundaries_nan_inf_and_encode_guard",
        "title": "Kiểm tra biên/âm CLI (--heartbeat, --interval, --drop, thiếu mật khẩu, nan/inf) và encode(allow_nan=False)",
        "reqs": "COM-001",
        "level": "COMPONENT",
        "type": "BOUNDARY;NEGATIVE",
        "priority": "P2",
        "data": "32 tổ hợp đầu vào CLI không hợp lệ (--heartbeat ngoài [15,30], --interval<=0, --drop<=0, thiếu mật khẩu, nan/inf/-inf ở 8 tham số số) + kiểm tra trực tiếp encode() với nan/inf/-inf",
        "expected": "Mọi tham số không hợp lệ bị từ chối với mã thoát 2; hàm encode() chặn NaN/Infinity bằng allow_nan=False (ValueError)",
        "srs_ref": "COM-001",
    },
    {
        "id": "TC-OOP6-06A",
        "method": "test_06a_simulated_network_drop",
        "title": "Giả mất mạng (--drop 3 --drop-after 0.5), không tính bản bị bỏ vào --count",
        "reqs": "COM-001",
        "level": "INTEGRATION",
        "type": "RELIABILITY;FUNCTIONAL",
        "priority": "P1",
        "data": "--mac A1B2C3D4E5F6 --interval 0.2 --count 10 --drop 3 --drop-after 0.5",
        "expected": "Không gửi telemetry/heartbeat trong cửa sổ mất mạng; bản bị bỏ không tính vào --count; sau nối lại nhận đủ 10/10 xác nhận, không trùng seq, thoát mã 0",
        "srs_ref": "COM-001",
    },
    {
        "id": "TC-OOP6-06B",
        "method": "test_06b_broker_container_outage_and_reconnect",
        "title": "Dừng container mqtt-broker 6 giây rồi bật lại, giả lập tự kết nối lại và hoàn tất --count",
        "reqs": "COM-001",
        "level": "INTEGRATION",
        "type": "RELIABILITY",
        "priority": "P1",
        "data": "--mac A1B2C3D4E5F6 --interval 0.8 --count 15; dừng container mqtt-broker 6s sau 3 bản tin đầu rồi bật lại",
        "expected": "Giả lập tự kết nối lại khi broker lên và hoàn tất đủ 15/15 bản tin được broker xác nhận, thoát mã 0",
        "srs_ref": "COM-001",
    },
    {
        "id": "TC-OOP6-06C",
        "method": "test_06c_unreachable_broker_ack_timeout_exit_2",
        "title": "Chạy --count 1 tới cổng không có broker: hết ACK_TIMEOUT (10s), thoát mã 2",
        "reqs": "COM-001",
        "level": "INTEGRATION",
        "type": "RELIABILITY;NEGATIVE",
        "priority": "P1",
        "data": "--mac A1B2C3D4E5F6 --host 127.0.0.1 --port <cổng trống> --count 1",
        "expected": "Hết ACK_TIMEOUT (10s), log thiếu xác nhận (0/1) và thoát mã 2 (không báo thành công giả)",
        "srs_ref": "COM-001",
    },
    {
        "id": "TC-OOP6-07A",
        "method": "test_07a_seq_persistence_across_runs",
        "title": "Duy trì trạng thái seq liên phiên qua .state/<MAC>.seq (0 trùng lặp)",
        "reqs": "COM-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;RELIABILITY",
        "priority": "P1",
        "data": "2 lượt liên tiếp --mac A1B2C3D4E5F6 --count 5 --interval 0.1 (không dùng --seq-start)",
        "expected": "Lượt 2 nối tiếp seq đúng từ .state/A1B2C3D4E5F6.seq; subscriber nhận 10 bản tin liên tiếp, 0 bản trùng seq",
        "srs_ref": "COM-001 (OOP-7 idempotency)",
    },
    {
        "id": "TC-OOP6-07B",
        "method": "test_07b_sigterm_atomic_state_no_replay",
        "title": "An toàn trạng thái .state/<MAC>.seq khi dừng đột ngột bằng SIGTERM",
        "reqs": "COM-001",
        "level": "INTEGRATION",
        "type": "RELIABILITY",
        "priority": "P1",
        "data": "Chạy --mac A1B2C3D4E5F6 --interval 0.2, gửi SIGTERM sau >= 3 bản tin rồi chạy lại --count 3",
        "expected": "Tệp .state/A1B2C3D4E5F6.seq không hỏng (ghi nguyên tử os.replace), lưu seq_cuối + 1; chạy lại không phát lại bất kỳ seq cũ nào",
        "srs_ref": "COM-001 (OOP-7 idempotency)",
    },
    {
        "id": "TC-OOP6-07C",
        "method": "test_07c_seq_start_override",
        "title": "Ghi đè seq khởi đầu bằng --seq-start 1000",
        "reqs": "COM-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "priority": "P2",
        "data": "--mac A1B2C3D4E5F6 --seq-start 1000 --count 3 --interval 0.1",
        "expected": "Bản tin đầu tiên mang đúng seq = 1000 (1000, 1001, 1002)",
        "srs_ref": "COM-001 (OOP-7 idempotency)",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_environment(stack_info: dict[str, str]) -> dict[str, Any]:
    selinux = "N/A"
    if shutil.which("getenforce"):
        res = subprocess.run(["getenforce"], capture_output=True, text=True, check=False)
        if res.returncode == 0:
            selinux = res.stdout.strip()

    os_pretty = f"{platform.system()} {platform.release()} ({platform.machine()})"
    os_release = Path("/etc/os-release")
    if os_release.is_file():
        for line in os_release.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("PRETTY_NAME="):
                os_pretty = f"{line.split('=', 1)[1].strip().strip('\"')} / {platform.release()} ({platform.machine()})"
                break

    return {
        "os": os_pretty,
        "uname": " ".join(platform.uname()),
        "selinux": selinux,
        "container_runtime": stack_info.get("runtime", "unknown"),
        "container_runtime_version": stack_info.get("runtime_version", "unknown"),
        "compose_tool": stack_info.get("compose_cmd", "unknown"),
        "compose_version": stack_info.get("compose_version", "unknown"),
        "mosquitto_image": "eclipse-mosquitto:2.0.20",
        "python": platform.python_version(),
        "paho_mqtt": getattr(paho.mqtt, "__version__", "unknown"),
    }


def format_platform(env_info: dict[str, Any]) -> str:
    return (
        f"{env_info['os']}; SELinux={env_info['selinux']}; "
        f"{env_info['container_runtime_version']} + {env_info['compose_tool']} ({env_info['compose_version']}); "
        f"{env_info['mosquitto_image']}; Python {env_info['python']}; paho-mqtt {env_info['paho_mqtt']}"
    )


def compute_provenance(source_dir: Path, sha: str) -> dict[str, Any]:
    files = {}
    for rel in PROVENANCE_FILES:
        fp = source_dir / rel
        if fp.is_file():
            files[rel] = {"sha256": sha256_file(fp), "bytes": fp.stat().st_size}
        else:
            files[rel] = {"missing": True}
    return {
        "repository": "ngnsusinn/aquacare-oosd",
        "pr": "#8",
        "commit_sha": sha,
        "files": files,
    }


def write_csv_bom_crlf(path: Path, rows: list[dict[str, str]]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS, lineterminator="\r\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def merge_into_shared_csv(shared_csv: Path, run_id: str, new_rows: list[dict[str, str]]):
    existing_rows: list[dict[str, str]] = []
    if shared_csv.is_file():
        with shared_csv.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("Test_Run_ID") != run_id:
                    existing_rows.append(row)
    all_rows = existing_rows + new_rows
    write_csv_bom_crlf(shared_csv, all_rows)


def main():
    parser = argparse.ArgumentParser(description="Chạy bộ kiểm thử tự động OOP-6 và xuất bằng chứng.")
    parser.add_argument("--source", required=True, help="Đường dẫn tới bản nguồn aquacare-oosd chứa deploy/ và tools/node-simulator/")
    parser.add_argument("--sha", required=True, help="Commit SHA đầy đủ của bản triển khai đang kiểm thử")
    parser.add_argument("--evidence", required=True, help="Thư mục lưu bằng chứng (ví dụ docs/testing/sprint-1/oop-16/RUN-20261217-01)")
    parser.add_argument("--run-id", default=None, help="Mã đợt chạy (mặc định lấy tên thư mục evidence)")
    parser.add_argument("--tester", default="Nguyễn Sun Sin", help="Tên người kiểm thử hoặc job CI")
    parser.add_argument("--environment", default="LOCAL", choices=["LOCAL", "CI"], help="Môi trường chạy (LOCAL hoặc CI)")
    parser.add_argument("--sprint", default="OOP Sprint 1", help="Tên sprint")
    parser.add_argument("--append-shared-csv", action="store_true", help="Gộp các dòng đợt chạy này vào docs/testing/test-results.csv")
    args = parser.parse_args()

    source_dir = Path(args.source).resolve()
    evidence_dir = Path(args.evidence).resolve()
    evidence_dir.mkdir(parents=True, exist_ok=True)
    run_id = args.run_id or evidence_dir.name
    date_part = datetime.now().astimezone().strftime("%Y%m%d")

    os.environ["AQUACARE_SRC"] = str(source_dir)
    suite_mod.CASE_RECORDS.clear()

    _, _, stack_info = suite_mod.detect_container_stack()
    env_info = collect_environment(stack_info)
    platform_str = format_platform(env_info)
    provenance = compute_provenance(source_dir, args.sha)

    # Chạy toàn bộ suite unittest và bắt log chi tiết
    log_buf = io.StringIO()
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(suite_mod.TestOOP6SimulatorAndMosquittoACL)
    runner = unittest.TextTestRunner(stream=log_buf, verbosity=2)
    run_started = suite_mod.iso_now()
    unittest_result = runner.run(suite)
    run_finished = suite_mod.iso_now()

    unittest_log_text = log_buf.getvalue()
    (evidence_dir / "unittest.log").write_text(unittest_log_text, encoding="utf-8")

    broker_log_text = "\n".join(getattr(suite_mod.TestOOP6SimulatorAndMosquittoACL, "broker_logs_archive", []))
    (evidence_dir / "mosquitto-broker.log").write_text(broker_log_text, encoding="utf-8")

    # Map lỗi / thất bại / skip từ unittest_result theo tên method (kể cả lỗi ở setUpClass)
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

    # Đường dẫn bằng chứng tương đối từ docs/testing/ (theo quy ước docs/testing/README.md)
    docs_testing_dir = REPO_ROOT / "docs" / "testing"
    try:
        rel_evidence = evidence_dir.relative_to(docs_testing_dir).as_posix()
    except ValueError:
        rel_evidence = evidence_dir.name

    evidence_urls = ";".join(
        [
            f"{rel_evidence}/unittest.log",
            f"{rel_evidence}/mosquitto-broker.log",
            f"{rel_evidence}/results.json",
            f"{rel_evidence}/environment.json",
            f"{rel_evidence}/provenance.json",
        ]
    )

    preconditions = (
        f"Bản PR #8 commit {args.sha[:12]} trong thư mục cô lập; "
        f"{env_info['container_runtime']} + {env_info['compose_tool']} với eclipse-mosquitto:2.0.20; "
        f"Python {env_info['python']} + paho-mqtt {env_info['paho_mqtt']} trong venv riêng; cổng 127.0.0.1:1883 trống"
    )

    runtime_note = (
        "Môi trường LOCAL dùng Podman + podman-compose (SELinux Enforcing) do host không cài Docker; "
        "CI chạy Docker Compose trên ubuntu-latest."
        if env_info["container_runtime"] == "podman"
        else f"Chạy trên {env_info['container_runtime']} + {env_info['compose_tool']}."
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
        exe_id = f"EXE-OOP-16-{date_part}-{idx:04d}"
        steps = (
            f"1. AQUACARE_SRC=<bản checkout {args.sha[:12]}> python tests/sprint-1/oop-16/run_oop06_verification.py ...; "
            f"2. Thực thi method {method} trong tests/sprint-1/oop-16/test_oop6_simulator_acl.py"
        )
        notes = (
            f"Jira OOP-16 / OOP-6 (label kiem-chung); tham chiếu {meta['srs_ref']}. "
            f"{runtime_note} Ngoài phạm vi đợt này: TLS 8883 & gộp infra/mosquitto (OOP-1), "
            f"offline-sync (Sprint 4), tải 500 node (NFR-PERF-003), tích hợp svc-iot-device (OOP-7). Không sửa mã sản phẩm."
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
        "task_qa": "OOP-16",
        "task_feature": "OOP-6",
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
            "TLS cổng 8883 và gộp ACL vào infra/mosquitto/ (OOP-1)",
            "Gửi bù ngoại tuyến offline-sync (Sprint 4, FR-DEV-002)",
            "Thử tải 500 node đồng thời (NFR-PERF-003 / TC-NFR-03)",
            "Tích hợp thực tế với svc-iot-device (OOP-7)",
        ],
        "review": "",
        "completion_status": "COMPLETED_CURRENT_SCOPE" if unittest_result.wasSuccessful() else "HAS_FAILURES",
    }

    (evidence_dir / "environment.json").write_text(json.dumps(env_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "results.json").write_text(json.dumps({"run_id": run_id, "cases": results_cases}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (evidence_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv_bom_crlf(evidence_dir / "test-results.csv", csv_rows)

    if args.append_shared_csv:
        merge_into_shared_csv(docs_testing_dir / "test-results.csv", run_id, csv_rows)

    # Tính SHA256SUMS.json cho toàn bộ tệp bằng chứng trong đợt chạy
    sha_map = {}
    for fp in sorted(evidence_dir.iterdir()):
        if fp.is_file() and fp.name != "SHA256SUMS.json":
            sha_map[fp.name] = sha256_file(fp)
    (evidence_dir / "SHA256SUMS.json").write_text(json.dumps(sha_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(unittest_log_text)
    print(f"Tổng hợp {run_id}: PASSED={counts['PASSED']}, FAILED={counts['FAILED']}, BLOCKED={counts['BLOCKED']}, SKIPPED={counts['SKIPPED']}, pass_rate={pass_rate}%, conclusion_rate={conclusion_rate}%")
    sys.exit(0 if unittest_result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
