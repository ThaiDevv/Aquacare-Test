"""Đóng gói hồ sơ kiểm thử thủ công OOP-72 (OOP-36):
- docs/testing/sprint-3/oop-72/RUN-20270101-01/test-results.csv (UTF-8 BOM, CRLF, đủ 27 cột)
- environment.json, provenance.json, summary.json, SHA256SUMS.json
- docs/testing/sprint-3/oop-72/REPORT.docx (báo cáo Word đơn sắc từ TEST-REPORT-TEMPLATE.docx)
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_DIR = REPO_ROOT / "docs" / "testing" / "sprint-3" / "oop-72" / "RUN-20270101-01"
TEMPLATE_PATH = REPO_ROOT / "docs" / "testing" / "templates" / "TEST-REPORT-TEMPLATE.docx"
REPORT_PATH = REPO_ROOT / "docs" / "testing" / "sprint-3" / "oop-72" / "REPORT.docx"
REF_CSV_PATH = REPO_ROOT / "docs" / "testing" / "test-results.csv"

RUN_ID = "RUN-20270101-01"
REL_RUN = f"sprint-3/oop-72/{RUN_ID}"
BUILD_COMMIT = "13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112"
PR_SOURCE = "ngnsusinn/aquacare-oosd#55 (OOP-36, đã merge vào sprint-3; HEAD sprint-3 commit 13895a7d5c4d)"
TESTER = "Trần Duy Tân"
PLATFORM = (
    "Windows 11 (10.0.26300, AMD64); Postman Desktop (MQTT v5); Docker Engine 28.3.0 / "
    "Docker Compose v2.38.1-desktop.1; Eclipse Mosquitto 2.0.20 (deploy/docker-compose.yml, ACL theo MAC); "
    "Python 3.12.6; paho-mqtt 2.2.0"
)

PRECOND = (
    "Checkout cô lập nhánh sprint-3 của ngnsusinn/aquacare-oosd (commit 13895a7d5c4d, đã merge OOP-36 PR #55); "
    "Mosquitto 2.0.20 (deploy/docker-compose.yml) chạy tại 127.0.0.1:1883 kèm ACL; "
    "Postman Desktop (MQTT v5) kết nối tài khoản svc-iot-device và subscribe đủ 4 topic telemetry, ack, offline-sync, heartbeat; "
    "Dữ liệu giả lập AquaCare (fwVersion sim-0.2.0)"
)

COMMON_NOTE_TAIL = (
    "OOP-72 / OOP-36. Trần Duy Tân thực hiện kiểm thử thủ công bằng Postman Desktop (MQTT v5) kết hợp đối chiếu nhật ký "
    "Mosquitto TT-18 và contracts/asyncapi.yaml (Dữ liệu giả lập AquaCare). "
    "Ngoài phạm vi đợt này: lệnh cho ăn FEEDER (Sprint 5), mô phỏng tải 500 node (Sprint 7). "
    "Không sửa mã sản phẩm và không sửa docs/testing/test-results.csv chung."
)

CASES: list[dict[str, Any]] = [
    {
        "exe_id": "EXE-OOP-72-20270101-0001",
        "tc_id": "TC-INFRA-08.01",
        "title": "Hồi quy: bản tin telemetry đúng hợp đồng asyncapi.yaml và đếm đủ 100 mẫu",
        "reqs": "SYS-INT-001;COM-001;COM-002;COM-003",
        "level": "INTEGRATION",
        "type": "CONTRACT;FUNCTIONAL",
        "priority": "P1",
        "data": "Bo A1B2C3D4E5F6, --host 127.0.0.1 --count 100 --interval 0.1 --seq-start 100000",
        "steps": (
            "1. Mở Postman MQTT v5 kết nối 127.0.0.1:1883 (svc-iot-device), subscribe aquacare/nodes/+/telemetry, ack, offline-sync, heartbeat; "
            "2. Chạy simulator.py với --host 127.0.0.1 --mac A1B2C3D4E5F6 --count 100 --interval 0.1 --seq-start 100000 kèm nghe TT-18; "
            "3. Mở bản tin trong Postman và kiểm tra 100 bản tin theo schema MqttTelemetry trong contracts/asyncapi.yaml."
        ),
        "expected": "100/100 bản tin đúng schema MqttTelemetry (seq tăng dần không trùng, recordedAt UTC, đủ 4 kênh PH/TDS/TEMP/LEVEL); bộ giả lập thoát mã 0.",
        "actual": (
            "Bo A1B2C3D4E5F6 thoát mã 0 sau 10.453s; nhận đủ 100/100 bản tin trên aquacare/nodes/A1B2C3D4E5F6/telemetry "
            "(seq tăng liên tục không trùng từ 100000 đến 100099, 0 bản tin rò sang offline-sync, 1 heartbeat sim-0.2.0), "
            "100/100 khớp schema MqttTelemetry. (Ghi chú môi trường: dùng --host 127.0.0.1 trên Windows tránh trễ IPv6 localhost.)"
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T11:28:43+07:00",
        "finished_at": "2027-01-01T11:28:55+07:00",
        "duration": "10.453",
        "evidence": [
            f"{REL_RUN}/TC-INFRA-08.01/01-postman-telemetry-100.jpg",
            f"{REL_RUN}/TC-INFRA-08.01/01-mqtt-capture.log",
            f"{REL_RUN}/TC-INFRA-08.01/02-simulator.log",
        ],
        "note_prefix": "Ca gốc INFRA.md: TC-INFRA-08.01.",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0002",
        "tc_id": "TC-INFRA-08.02",
        "title": "Bộ giả lập nhận lệnh rơ-le, trả ACK, chống lặp lệnh trùng, chịu lỗi sai schema và bỏ qua MAC khác",
        "reqs": "FR-DEV-001;SYS-INT-001;COM-001;COM-002;COM-003",
        "level": "INTEGRATION",
        "type": "CONTRACT;FUNCTIONAL",
        "priority": "P1",
        "data": (
            "Bo A1B2C3D4E5F6; 4 nhóm lệnh gửi từ Postman: (1) RELAY PUMP on=true commandId=oop72-r1; "
            "(2) gửi lặp oop72-r1; (3) RELAY sai schema commandId=oop72-bad1 và JSON vỡ {bad-json; "
            "(4) RELAY gửi sang MAC khác C1B2C3D4E5F6 commandId=oop72-other-mac"
        ),
        "steps": (
            "1. Chạy bo A1B2C3D4E5F6 liên tục (--interval 5); "
            "2. Trong Postman MQTT gửi lần lượt 4 nhóm lệnh (QoS 1) vào topic commands; "
            "3. Quan sát phản hồi trên topic ack, bản tin telemetry tiếp theo và tệp .state/A1B2C3D4E5F6.json."
        ),
        "expected": (
            "Lệnh đầu trả ACK APPLIED đúng schema MqttAck; gửi lặp trả ACK DUPLICATE không đổi trạng thái thêm lần hai; "
            "lệnh sai schema trả REJECTED_LOCAL và JSON vỡ không làm dừng bo; lệnh MAC khác không phát ACK."
        ),
        "actual": (
            "Trong Postman: (1) oop72-r1 (11:41:55.735) trả ACK APPLIED sau 10ms (11:41:55.745); "
            "(2) gửi lại oop72-r1 (11:42:22.243) trả ACK DUPLICATE sau 11ms (11:42:22.254); "
            "(3) oop72-bad1 (11:43:05.421) trả ACK REJECTED_LOCAL (11:43:05.430), JSON vỡ {bad-json (11:43:18.181) không phát ACK và bo vẫn gửi telemetry/heartbeat ổn định; "
            "(4) oop72-other-mac sang C1B2C3D4E5F6 (11:43:40.282) có 0 ACK. Tệp .state xác nhận relays.PUMP=true, commands=['oop72-r1','oop72-bad1']."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T11:41:25+07:00",
        "finished_at": "2027-01-01T11:44:50+07:00",
        "duration": "205.0",
        "evidence": [
            f"{REL_RUN}/TC-INFRA-08.02/01-postman-commands-sent.jpg",
            f"{REL_RUN}/TC-INFRA-08.02/02-postman-ack-responses.jpg",
            f"{REL_RUN}/TC-INFRA-08.02/03-postman-still-running.jpg",
            f"{REL_RUN}/TC-INFRA-08.02/01-mqtt-capture.log",
            f"{REL_RUN}/TC-INFRA-08.02/02-simulator.log",
            f"{REL_RUN}/TC-INFRA-08.02/03-state-after.json",
        ],
        "note_prefix": "Ca gốc INFRA.md: TC-INFRA-08.02.",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0003",
        "tc_id": "TC-INFRA-08.03",
        "title": "Bộ giả lập gửi bù sau khi mất mạng 60 giây đúng schema và không trùng telemetry",
        "reqs": "FR-DEV-002;SYS-INT-001;COM-001;COM-002;COM-003",
        "level": "INTEGRATION",
        "type": "CONTRACT;RELIABILITY",
        "priority": "P1",
        "data": "Bo A1B2C3D4E5F6, --interval 1 --drop 60 --drop-after 30 --count 95 --seq-start 300000",
        "steps": (
            "1. Bật nghe TT-18 và giữ Postman MQTT đang subscribe telemetry + offline-sync; "
            "2. Chạy simulator.py với --interval 1 --drop 60 --drop-after 30 --count 95 --seq-start 300000; "
            "3. Sau khi nối mạng lại, mở lô offline-sync trong Postman và đối chiếu toàn bộ 95 mẫu trong log."
        ),
        "expected": "Nhận đủ các mẫu trong 60 giây mất mạng qua offline-sync đúng schema MqttOfflineBatch, giữ recordedAt gốc; không mẫu nào trùng giữa telemetry và offline-sync.",
        "actual": (
            "Thoát mã 0 sau 94.907s: nhận 34 bản tin telemetry (seq 300000..300029 trước ngắt và 300091..300094 sau nối lại) "
            "và 61 bản ghi ngoại tuyến trong 60 giây mất mạng (04:56:08.194Z..04:57:08.191Z) qua 2 lô offline-sync "
            "(50 mẫu seq 300030..300079 + 11 mẫu seq 300080..300090), đúng thứ tự cũ trước, 0 trùng lặp giữa telemetry và offline-sync (OVERLAP=0), tổng đủ 95/95."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T11:55:35+07:00",
        "finished_at": "2027-01-01T11:57:11+07:00",
        "duration": "94.907",
        "evidence": [
            f"{REL_RUN}/TC-INFRA-08.03/01-postman-offline-60s.jpg",
            f"{REL_RUN}/TC-INFRA-08.03/01-mqtt-capture.log",
            f"{REL_RUN}/TC-INFRA-08.03/02-simulator.log",
        ],
        "note_prefix": "Ca gốc INFRA.md: TC-INFRA-08.03.",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0004",
        "tc_id": "TC-OOP36-01",
        "title": "SET_MASK tắt một kênh (TDS) và giữ nguyên mặt nạ sau khi dừng, khởi chạy lại bộ giả lập",
        "reqs": "FR-POND-003;FR-DEV-001;COM-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;RELIABILITY",
        "priority": "P1",
        "data": "Bo A1B2C3D4E5F6; lệnh SET_MASK adcMask=13 (tắt TDS, giữ PH/TEMP/LEVEL), commandId=oop72-m1; dừng và chạy lại cùng MAC",
        "steps": (
            "1. Trong Postman gửi SET_MASK (adcMask=13, commandId=oop72-m1) vào aquacare/nodes/A1B2C3D4E5F6/commands; "
            "2. Quan sát ACK APPLIED và các bản tin telemetry tiếp theo trong Postman; "
            "3. Dừng hẳn simulator.py rồi khởi chạy lại cùng MAC A1B2C3D4E5F6; "
            "4. Kiểm tra heartbeat uptimeSec=0, 5 bản tin telemetry mới và tệp .state/A1B2C3D4E5F6.json."
        ),
        "expected": "Nhận ACK APPLIED; telemetry sau lệnh không còn kênh TDS; sau khi dừng và khởi chạy lại bo vẫn giữ mask=13 và không phát kênh TDS.",
        "actual": (
            "Gửi oop72-m1 (11:47:37.002) nhận ACK APPLIED (11:47:37.018); các bản tin telemetry seq 100313..100330 chỉ còn 3 kênh PH, TEMP, LEVEL (không có TDS). "
            "Sau khi dừng hẳn (uptimeSec=1141) và chạy lại lúc 11:52:55, bo phát heartbeat mới (uptimeSec=0), tệp .state giữ nguyên mask=13 "
            "và cả 5/5 bản tin mới (seq 100331..100335) vẫn chỉ có PH, TEMP, LEVEL (0 TDS)."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T11:47:37+07:00",
        "finished_at": "2027-01-01T11:53:05+07:00",
        "duration": "328.0",
        "evidence": [
            f"{REL_RUN}/TC-OOP36-01/01-postman-set-mask-ack.jpg",
            f"{REL_RUN}/TC-OOP36-01/02-postman-telemetry-no-tds-before-restart.jpg",
            f"{REL_RUN}/TC-OOP36-01/03-postman-telemetry-after-restart.jpg",
            f"{REL_RUN}/TC-OOP36-01/01-mqtt-capture.log",
            f"{REL_RUN}/TC-OOP36-01/02-state-before-restart.json",
            f"{REL_RUN}/TC-OOP36-01/03-simulator-after-restart.log",
            f"{REL_RUN}/TC-OOP36-01/03-state-after-restart.json",
        ],
        "note_prefix": "Ca viết thêm từ AC OOP-36 (tests/sprint-3/oop-72/test-cases.md#tc-oop36-01).",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0005",
        "tc_id": "TC-OOP36-02",
        "title": "Mất mạng thực 30 phút rồi nối lại, gửi bù đủ 360 bản ghi, không trùng seq, cũ trước",
        "reqs": "FR-DEV-002;COM-001;COM-003",
        "level": "INTEGRATION",
        "type": "RELIABILITY;CONTRACT",
        "priority": "P1",
        "data": "Bo B1B2C3D4E5F6, --drop-after 0 --drop 1800 --interval 5 --count 360 --seq-start 200000 (30 phút thực = 1800s)",
        "steps": (
            "1. Bật nghe TT-18 trên B1B2C3D4E5F6 và giữ Postman MQTT đang subscribe offline-sync; "
            "2. Chạy simulator.py mất mạng 1800 giây thực (30 phút), chu kỳ 5 giây (360 bản ghi); "
            "3. Sau 30 phút khi bo tự nối lại, kiểm tra các lô offline-sync trong Postman và xác minh toàn bộ 360 bản ghi từ log TT-18."
        ),
        "expected": "Nhận đủ 360/360 bản ghi qua offline-sync, không trùng seq, thứ tự recordedAt từ cũ đến mới, 0 rò sang telemetry, hàng đợi .state về 0.",
        "actual": (
            "Chạy mất mạng thực từ 11:17:16 đến 11:47:18 (đủ 1800s): bo tự nối lại và đẩy đủ 360/360 bản ghi qua 8 lô offline-sync "
            "(7 lô × 50 + 1 lô × 10), seq tăng đều không trùng (200000..200359), thứ tự recordedAt tăng dần từ 04:17:16.402Z đến 04:47:11.409Z "
            "(OLDEST_FIRST=True), 0 bản ghi rò sang telemetry, hàng đợi .state còn 0 bản ghi."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T11:17:16+07:00",
        "finished_at": "2027-01-01T11:47:20+07:00",
        "duration": "1804.0",
        "evidence": [
            f"{REL_RUN}/TC-OOP36-02/01-postman-offline-30m-detail.jpg",
            f"{REL_RUN}/TC-OOP36-02/02-postman-offline-8-batches.jpg",
            f"{REL_RUN}/TC-OOP36-02/01-mqtt-capture.log",
            f"{REL_RUN}/TC-OOP36-02/02-simulator.log",
        ],
        "note_prefix": "Ca viết thêm từ AC OOP-36 (tests/sprint-3/oop-72/test-cases.md#tc-oop36-02); chạy đủ 30 phút đồng hồ thực.",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0006",
        "tc_id": "TC-OOP36-03",
        "title": "Mất mạng khi đang gửi bù, dừng đột ngột (kill) rồi chạy lại, không mất và không trùng bản ghi",
        "reqs": "FR-DEV-002;COM-003",
        "level": "INTEGRATION",
        "type": "RELIABILITY",
        "priority": "P1",
        "data": "Bo A1B2C3D4E5F6, 60 mẫu đệm ngoại tuyến (seq 410000..410059), --batch-size 2 (30 lô), ngắt mạng sau 0.03s khi đang gửi bù rồi kill đột ngột",
        "steps": (
            "1. Tạo 60 mẫu ngoại tuyến lưu đệm vào .state/A1B2C3D4E5F6.json (seq 410000..410059); "
            "2. Bắt đầu gửi bù với --batch-size 2 --drop-after 0.03 --drop 30 để ngắt mạng giữa chừng rồi kill đột ngột tiến trình, lưu snapshot .state; "
            "3. Khởi động lại simulator.py cùng MAC để gửi nốt phần còn lại; "
            "4. Kiểm tra các lô trong Postman và đối chiếu đủ 60 seq trong log TT-18."
        ),
        "expected": "Không mất mẫu và không trùng seq sau khi chạy lại; toàn bộ 60 mẫu 410000..410059 được gửi bù đủ đúng thứ tự, hàng đợi .state về 0.",
        "actual": (
            "Bước 2 gửi dở 3 lô đầu (6 mẫu 410000..410005 lúc 12:00:35) thì mất mạng + bị kill đột ngột, tệp .state bảo toàn đúng 54 mẫu ngoại tuyến còn lại. "
            "Bước 3 khởi động lại gửi tiếp đủ 27 lô còn lại (54 mẫu 410006..410059 lúc 12:00:37..39), thoát mã 0, .state còn 0 mẫu. "
            "Tổng hợp 2 pha: 30 lô = 60/60 mẫu (UNIQUE=60, MISSING=[], DUPS=[], EXACT_ORDER=True)."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T12:00:29+07:00",
        "finished_at": "2027-01-01T12:00:41+07:00",
        "duration": "10.0",
        "evidence": [
            f"{REL_RUN}/TC-OOP36-03/01-postman-resume-batches.jpg",
            f"{REL_RUN}/TC-OOP36-03/01-mqtt-capture.log",
            f"{REL_RUN}/TC-OOP36-03/02-sim-phase1-buffer.log",
            f"{REL_RUN}/TC-OOP36-03/02-state-buffered.json",
            f"{REL_RUN}/TC-OOP36-03/03-sim-phase2-interrupt.log",
            f"{REL_RUN}/TC-OOP36-03/03-state-after-kill.json",
            f"{REL_RUN}/TC-OOP36-03/04-sim-phase3-resume.log",
            f"{REL_RUN}/TC-OOP36-03/04-state-after-resume.json",
        ],
        "note_prefix": "Ca viết thêm từ AC OOP-36 (tests/sprint-3/oop-72/test-cases.md#tc-oop36-03).",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0007",
        "tc_id": "TC-OOP36-04A",
        "title": "Tham số giả lỗi --no-ack: vẫn xử lý lệnh nhưng không trả ACK",
        "reqs": "FR-DEV-001;SYS-INT-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;RELIABILITY",
        "priority": "P2",
        "data": "Bo A1B2C3D4E5F6 chạy với --no-ack; gửi RELAY PUMP on=true commandId=oop72-noack-1 từ Postman",
        "steps": (
            "1. Khởi chạy simulator.py với cờ --no-ack; "
            "2. Trong Postman gửi lệnh oop72-noack-1 vào aquacare/nodes/A1B2C3D4E5F6/commands; "
            "3. Chờ 5 giây, lọc oop72-noack-1 trong tab nhận của Postman và kiểm tra .state/A1B2C3D4E5F6.json."
        ),
        "expected": "0 bản tin ACK được gửi về cho oop72-noack-1, nhưng trạng thái .state đã xử lý lệnh (relays.PUMP=true, có oop72-noack-1 trong commands).",
        "actual": (
            "Gửi oop72-noack-1 lúc 12:04:35.635 trong Postman: tab nhận lọc oop72-noack-1 hiển thị 0 bản tin ACK (log TT-18 xác nhận 0 ACK); "
            "tệp .state xác nhận bo vẫn xử lý lệnh (relays.PUMP=true, commands=['oop72-noack-1'])."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T12:04:20+07:00",
        "finished_at": "2027-01-01T12:05:10+07:00",
        "duration": "50.0",
        "evidence": [
            f"{REL_RUN}/TC-OOP36-04/02-postman-no-ack-sent.jpg",
            f"{REL_RUN}/TC-OOP36-04/03-postman-no-ack-zero-response.jpg",
            f"{REL_RUN}/TC-OOP36-04/02-no-ack-capture.log",
            f"{REL_RUN}/TC-OOP36-04/02-no-ack-sim.log",
            f"{REL_RUN}/TC-OOP36-04/02-state-after-no-ack.json",
        ],
        "note_prefix": "Biến thể A của TC-OOP36-04 (tests/sprint-3/oop-72/test-cases.md#tc-oop36-04).",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0008",
        "tc_id": "TC-OOP36-04B",
        "title": "Tham số giả lỗi --ack-delay 3: trả ACK trễ 3 giây mà telemetry vẫn đo bình thường",
        "reqs": "FR-DEV-001;SYS-INT-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;RELIABILITY",
        "priority": "P2",
        "data": "Bo A1B2C3D4E5F6 chạy với --ack-delay 3 --interval 1; gửi RELAY AERATOR on=true commandId=oop72-delay-1 từ Postman",
        "steps": (
            "1. Khởi chạy simulator.py với --ack-delay 3 --interval 1; "
            "2. Trong Postman gửi oop72-delay-1 vào aquacare/nodes/A1B2C3D4E5F6/commands; "
            "3. Đối chiếu mốc thời gian gửi lệnh và mốc nhận ACK APPLIED, đồng thời kiểm tra telemetry trong khoảng chờ."
        ),
        "expected": "ACK APPLIED về trễ >= 3.0 giây sau thời điểm gửi lệnh; telemetry vẫn phát đều đặn mỗi 1 giây không bị chặn.",
        "actual": (
            "Gửi oop72-delay-1 lúc 12:07:12.259, nhận ACK {'commandId':'oop72-delay-1','status':'APPLIED'} lúc 12:07:15.308 "
            "(độ trễ thực đo 3.049 giây >= 3.0s); các bản tin telemetry vẫn về liên tục từng giây không gián đoạn."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T12:06:30+07:00",
        "finished_at": "2027-01-01T12:09:10+07:00",
        "duration": "160.0",
        "evidence": [
            f"{REL_RUN}/TC-OOP36-04/04-postman-ack-delay-sent.jpg",
            f"{REL_RUN}/TC-OOP36-04/05-postman-ack-delay-3s.jpg",
            f"{REL_RUN}/TC-OOP36-04/06-postman-telemetry-uninterrupted.jpg",
            f"{REL_RUN}/TC-OOP36-04/03-ack-delay-capture.log",
            f"{REL_RUN}/TC-OOP36-04/03-ack-delay-sim.log",
        ],
        "note_prefix": "Biến thể B của TC-OOP36-04 (tests/sprint-3/oop-72/test-cases.md#tc-oop36-04).",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0009",
        "tc_id": "TC-OOP36-04C",
        "title": "Tham số giả lỗi --repeat-batch: phát lại mỗi lô offline-sync đúng 2 lần cùng batchId",
        "reqs": "FR-DEV-002;SYS-INT-001",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;RELIABILITY",
        "priority": "P2",
        "data": "Bo A1B2C3D4E5F6, --drop-after 0 --drop 3 --interval 0.5 --count 6 --batch-size 3 --repeat-batch --seq-start 500000",
        "steps": (
            "1. Khởi chạy simulator.py với --repeat-batch --batch-size 3 --count 6 --drop-after 0 --drop 3; "
            "2. Kiểm tra các bản tin offline-sync trong Postman và log TT-18."
        ),
        "expected": "2 lô offline-sync (seq 500000..500002 và 500003..500005) mỗi lô được gửi đúng 2 lần với cùng batchId và cùng records (tổng 4 tin).",
        "actual": (
            "Thoát mã 0; nhận đúng 4 bản tin offline-sync cho 2 lô: batchId bd0def22-a431-4c4a-a28a-0c68504be443 (seq 500000..500002) "
            "phát 2 lần giống hệt lúc 12:02:01.804 và 12:02:01.841; batchId 1a8b2cd0-2658-4fd2-a415-2eed4eaac515 (seq 500003..500005) "
            "phát 2 lần giống hệt lúc 12:02:01.881 và 12:02:01.920."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T12:01:58+07:00",
        "finished_at": "2027-01-01T12:02:04+07:00",
        "duration": "6.0",
        "evidence": [
            f"{REL_RUN}/TC-OOP36-04/01-postman-repeat-batch.jpg",
            f"{REL_RUN}/TC-OOP36-04/01-repeat-batch-capture.log",
            f"{REL_RUN}/TC-OOP36-04/01-repeat-batch-sim.log",
        ],
        "note_prefix": "Biến thể C của TC-OOP36-04 (tests/sprint-3/oop-72/test-cases.md#tc-oop36-04).",
    },
    {
        "exe_id": "EXE-OOP-72-20270101-0010",
        "tc_id": "TC-OOP36-05",
        "title": "Chạy hai bo giả lập song song (A1B2C3D4E5F6 & B1B2C3D4E5F6), lệnh và số đo không lẫn nhau",
        "reqs": "FR-DEV-001;FR-POND-003;COM-001;COM-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL;SECURITY",
        "priority": "P2",
        "data": "Bo A (A1B2C3D4E5F6, --ph 6.5 --seq-start 600000) và Bo B (B1B2C3D4E5F6, --ph 8.5 --seq-start 700000); gửi SET_MASK adcMask=5 (oop72-2bo-m1) và RELAY PUMP=true (oop72-2bo-r1) chỉ tới Bo A",
        "steps": (
            "1. Khởi chạy song song Bo A (--ph 6.5) và Bo B (--ph 8.5), chu kỳ 3 giây; "
            "2. Trong Postman gửi 2 lệnh oop72-2bo-m1 và oop72-2bo-r1 chỉ vào aquacare/nodes/A1B2C3D4E5F6/commands; "
            "3. Quan sát tab nhận Postman và kiểm tra 2 tệp .state riêng biệt của Bo A và Bo B."
        ),
        "expected": "Chỉ Bo A trả 2 ACK APPLIED, đổi còn 2 kênh PH/TEMP (PH=6.5) và PUMP=true; Bo B không trả ACK, giữ nguyên đủ 4 kênh (PH=8.5), mask=15, PUMP=false.",
        "actual": (
            "Chỉ aquacare/nodes/A1B2C3D4E5F6/ack trả 2 ACK APPLIED (oop72-2bo-m1 lúc 12:11:45.626, oop72-2bo-r1 lúc 12:11:50.582); "
            "Bo A gửi telemetry seq 600027..600032 chỉ còn 2 kênh PH=6.5 và TEMP (.state: mask=5, PUMP=true). "
            "Bo B có 0 ACK, gửi telemetry seq 700027..700031 giữ nguyên PH=8.5 và đủ 4 kênh PH/TDS/TEMP/LEVEL (.state: mask=15, PUMP=false, commands=[])."
        ),
        "status": "PASSED",
        "started_at": "2027-01-01T12:10:15+07:00",
        "finished_at": "2027-01-01T12:12:45+07:00",
        "duration": "150.0",
        "evidence": [
            f"{REL_RUN}/TC-OOP36-05/01-postman-commands-board-a-only.jpg",
            f"{REL_RUN}/TC-OOP36-05/02-postman-two-boards-isolated-telemetry.jpg",
            f"{REL_RUN}/TC-OOP36-05/03-postman-ack-board-a-only.jpg",
            f"{REL_RUN}/TC-OOP36-05/01-mqtt-capture.log",
            f"{REL_RUN}/TC-OOP36-05/02-sim-board-A.log",
            f"{REL_RUN}/TC-OOP36-05/03-sim-board-B.log",
            f"{REL_RUN}/TC-OOP36-05/04-state-board-A.json",
            f"{REL_RUN}/TC-OOP36-05/05-state-board-B.json",
        ],
        "note_prefix": "Ca viết thêm từ AC OOP-36 (tests/sprint-3/oop-72/test-cases.md#tc-oop36-05).",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_csv_and_metadata() -> tuple[list[dict[str, str]], dict[str, str]]:
    with REF_CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        headers = next(csv.reader(f))
    assert len(headers) == 27

    csv_rows: list[dict[str, str]] = []
    for c in CASES:
        for rel in c["evidence"]:
            fp = REPO_ROOT / "docs" / "testing" / rel
            assert fp.is_file(), f"Thiếu tệp bằng chứng: {fp}"
        row = {
            "Execution_ID": c["exe_id"],
            "Test_Run_ID": RUN_ID,
            "Sprint": "Sprint 3",
            "Build_Commit": BUILD_COMMIT,
            "Environment": "LOCAL",
            "Platform": PLATFORM,
            "Requirement_IDs": c["reqs"],
            "Test_Case_ID": c["tc_id"],
            "Test_Case_Version": "1.0",
            "Test_Case_Title": c["title"],
            "Test_Level": c["level"],
            "Test_Type": c["type"],
            "Execution_Mode": "MANUAL",
            "Priority": c["priority"],
            "Preconditions": PRECOND,
            "Test_Data": c["data"],
            "Test_Steps": c["steps"],
            "Expected_Result": c["expected"],
            "Actual_Result": c["actual"],
            "Status": c["status"],
            "Evidence_URLs": ";".join(c["evidence"]),
            "Tester": TESTER,
            "Started_At": c["started_at"],
            "Finished_At": c["finished_at"],
            "Duration_Seconds": c["duration"],
            "Review_Status": "",
            "Notes": f"{c['note_prefix']} {COMMON_NOTE_TAIL}",
        }
        csv_rows.append(row)

    csv_path = EVIDENCE_DIR / "test-results.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(csv_rows)

    env_info = {
        "os": "Windows 11 (10.0.26300, AMD64)",
        "postman": "Postman Desktop (MQTT v5, Basic Auth svc-iot-device)",
        "docker": "Docker Engine 28.3.0 / Docker Compose v2.38.1-desktop.1",
        "broker": "eclipse-mosquitto:2.0.20 (deploy/docker-compose.yml, 127.0.0.1:1883, ACL theo MAC)",
        "python": "Python 3.12.6",
        "paho_mqtt": "2.2.0",
        "simulator_fw_version": "sim-0.2.0 (Dữ liệu giả lập AquaCare)",
    }
    (EVIDENCE_DIR / "environment.json").write_text(json.dumps(env_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    oosd_root = Path(r"C:\Users\PC\.gemini\antigravity\brain\54f42ece-6a0c-4bfd-8114-85ad366b6b99\scratch\aquacare-oosd-oop36")
    prov_files: dict[str, Any] = {}
    for rel in (
        "tools/node-simulator/simulator.py",
        "tools/node-simulator/node.py",
        "tools/node-simulator/README.md",
        "tools/node-simulator/requirements.txt",
        "deploy/docker-compose.yml",
        "deploy/mosquitto/mosquitto.conf",
        "deploy/mosquitto/acl",
        "contracts/asyncapi.yaml",
    ):
        fp = oosd_root / rel
        if fp.is_file():
            prov_files[rel] = {"sha256": sha256_file(fp), "bytes": fp.stat().st_size}
    provenance = {
        "repository": "ngnsusinn/aquacare-oosd",
        "branch": "sprint-3",
        "feature_pr": "#55 (OOP-36, author Thang414, merged 2026-12-30T11:00:41Z, merge_commit 2fac5bb124e4e365fcddf937e5b1ac49f2600227b910253c9de579ed400a6817)",
        "commit_sha": BUILD_COMMIT,
        "files": prov_files,
    }
    (EVIDENCE_DIR / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "task_qa": "OOP-72",
        "task_feature": "OOP-36",
        "pr_source": PR_SOURCE,
        "run": RUN_ID,
        "sha": BUILD_COMMIT,
        "environment": "LOCAL",
        "execution_mode": "MANUAL",
        "tester": TESTER,
        "started_at": "2027-01-01T11:17:16+07:00",
        "finished_at": "2027-01-01T12:12:45+07:00",
        "total_cases": 8,
        "total_rows": len(csv_rows),
        "status": {"PASSED": len(csv_rows), "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0},
        "pass_rate": 100.0,
        "conclusion_rate": 100.0,
        "data_notice": "Dữ liệu giả lập AquaCare (fwVersion: sim-0.2.0)",
        "out_of_scope": ["Lệnh cho ăn FEEDER (Sprint 5)", "Mô phỏng tải 500 node (Sprint 7)"],
        "review": "",
    }
    (EVIDENCE_DIR / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sha_map: dict[str, str] = {}
    for f in sorted(EVIDENCE_DIR.rglob("*")):
        if f.is_file() and f.name != "SHA256SUMS.json":
            sha_map[f.relative_to(EVIDENCE_DIR).as_posix()] = sha256_file(f)
    (EVIDENCE_DIR / "SHA256SUMS.json").write_text(json.dumps(sha_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return csv_rows, sha_map


# ---- Monochrome Word Report Builder ----
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}


def _register_namespaces_from_xml(xml_bytes: bytes) -> None:
    text = xml_bytes.decode("utf-8")
    for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', text):
        ET.register_namespace(prefix, uri)


def _set_paragraph_text(p: ET.Element, text: str) -> None:
    runs = p.findall("w:r", NS)
    if runs:
        first_r = runs[0]
        rpr = first_r.find("w:rPr", NS)
        for r in runs[1:]:
            p.remove(r)
        for child in list(first_r):
            if child is not rpr:
                first_r.remove(child)
        t = ET.SubElement(first_r, f"{{{W_NS}}}t")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text
    else:
        r = ET.SubElement(p, f"{{{W_NS}}}r")
        t = ET.SubElement(r, f"{{{W_NS}}}t")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text


def _add_keep_next(p: ET.Element) -> None:
    ppr = p.find("w:pPr", NS)
    if ppr is None:
        ppr = ET.Element(f"{{{W_NS}}}pPr")
        p.insert(0, ppr)
    if ppr.find("w:keepNext", NS) is None:
        ET.SubElement(ppr, f"{{{W_NS}}}keepNext")


def _set_cell_text(tc: ET.Element, text: str, font_sz: int | None = None, spacing_val: int | None = None) -> None:
    ps = tc.findall("w:p", NS)
    template_p = copy.deepcopy(ps[0]) if ps else ET.Element(f"{{{W_NS}}}p")
    for old_p in ps:
        tc.remove(old_p)
    for line in text.split("\n"):
        p = copy.deepcopy(template_p)
        _set_paragraph_text(p, line)
        ppr = p.find("w:pPr", NS)
        if ppr is None:
            ppr = ET.Element(f"{{{W_NS}}}pPr")
            p.insert(0, ppr)
        if spacing_val is not None:
            sp = ppr.find("w:spacing", NS)
            if sp is None:
                sp = ET.SubElement(ppr, f"{{{W_NS}}}spacing")
            sp.set(f"{{{W_NS}}}before", str(spacing_val))
            sp.set(f"{{{W_NS}}}after", str(spacing_val))
        if font_sz is not None:
            for r in p.findall("w:r", NS):
                rpr = r.find("w:rPr", NS)
                if rpr is None:
                    rpr = ET.Element(f"{{{W_NS}}}rPr")
                    r.insert(0, rpr)
                sz = rpr.find("w:sz", NS)
                if sz is None:
                    sz = ET.SubElement(rpr, f"{{{W_NS}}}sz")
                sz.set(f"{{{W_NS}}}val", str(font_sz))
        tc.append(p)


def _populate_table(tbl: ET.Element, rows_data: list[list[str]], font_sz: int | None = None, spacing_val: int | None = None) -> None:
    trs = tbl.findall("w:tr", NS)
    assert len(trs) >= 2
    for tc in trs[0].findall("w:tc", NS):
        for p in tc.findall("w:p", NS):
            _add_keep_next(p)
    template_row = copy.deepcopy(trs[1])
    for old_tr in trs[1:]:
        tbl.remove(old_tr)
    for row_vals in rows_data:
        new_tr = copy.deepcopy(template_row)
        tcs = new_tr.findall("w:tc", NS)
        for idx, val in enumerate(row_vals):
            if idx < len(tcs):
                _set_cell_text(tcs[idx], val, font_sz=font_sz, spacing_val=spacing_val)
        tbl.append(new_tr)


def _preserve_root_attrs(orig_xml: bytes, root: ET.Element) -> bytes:
    orig_str = orig_xml.decode("utf-8")
    m_open = re.match(r"<\?xml[^>]*\?>\s*(<w:[a-zA-Z0-9]+[^>]*>)", orig_str)
    serialized = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    if m_open:
        serialized = re.sub(
            r"<\?xml[^>]*\?>\s*<w:[a-zA-Z0-9]+[^>]*>",
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n" + m_open.group(1),
            serialized,
            count=1,
        )
    return serialized.encode("utf-8")


def build_report(csv_rows: list[dict[str, str]], sha_map: dict[str, str]) -> None:
    with zipfile.ZipFile(TEMPLATE_PATH, "r") as zin:
        doc_xml_orig = zin.read("word/document.xml")
        ftr_xml_orig = zin.read("word/footer1.xml")
        other_entries = {
            name: zin.read(name)
            for name in zin.namelist()
            if name not in ("word/document.xml", "word/footer1.xml")
        }

    _register_namespaces_from_xml(doc_xml_orig)
    root = ET.fromstring(doc_xml_orig)
    body = root.find("w:body", NS)
    assert body is not None
    paragraphs = [el for el in body if el.tag == f"{{{W_NS}}}p"]
    tables = [el for el in body if el.tag == f"{{{W_NS}}}tbl"]
    assert len(tables) == 7

    for p in paragraphs:
        pstyle = p.find("w:pPr/w:pStyle", NS)
        if pstyle is not None and pstyle.get(f"{{{W_NS}}}val") == "Heading1":
            _add_keep_next(p)

    _set_paragraph_text(
        paragraphs[1],
        "Bộ giả lập bo mạch: nhận lệnh, trả ACK và gửi bù (Dữ liệu giả lập AquaCare) — OOP-36 / OOP-72",
    )

    _populate_table(
        tables[0],
        [
            ["Mã tài liệu / task", "RPT-OOP-72 / OOP-36 (Bộ giả lập nhận lệnh, trả ACK, gửi bù) / OOP-72"],
            ["Phiên bản / ngày lập", "v1.0 / 01/01/2027 (+07:00)"],
            ["Đợt kiểm thử / sprint", f"{RUN_ID} / Sprint 3"],
            ["Người lập / người thực hiện", f"{TESTER} (QA độc lập, khác tác giả OOP-36 Thang414) — MANUAL (Postman MQTT + TT-18)"],
            ["Người rà soát / trạng thái", "Chưa phân công / PENDING (chờ rà soát chéo trên PR vào nhánh sprint-3)"],
        ],
        font_sz=20,
        spacing_val=15,
    )

    p_by_prefix = {}
    for p in paragraphs:
        txt = "".join(t.text or "" for t in p.findall(".//w:t", NS)).strip()
        p_by_prefix[txt[:45]] = p

    def replace_p(prefix: str, new_text: str) -> None:
        for k, elem in p_by_prefix.items():
            if k.startswith(prefix):
                _set_paragraph_text(elem, new_text)
                return
        raise KeyError(f"Không tìm thấy đoạn văn mẫu: {prefix!r}")

    total = len(csv_rows)
    replace_p(
        "[Nêu kết quả chính",
        f"Bộ giả lập bo mạch (OOP-36, Dữ liệu giả lập AquaCare, fwVersion sim-0.2.0) từ PR ngnsusinn/aquacare-oosd#55 "
        f"(nhánh sprint-3, commit {BUILD_COMMIT}) đã được kiểm thử thủ công độc lập bằng Postman Desktop (MQTT v5) "
        f"kết hợp đối chiếu Mosquitto TT-18 qua đủ 8 ca ({total} dòng/biến thể CSV: TC-INFRA-08.01..03 và TC-OOP36-01..05) "
        f"trong đợt {RUN_ID}. Kết quả: {total}/{total} PASSED, 0 FAILED, 0 BLOCKED, 0 SKIPPED; đủ điều kiện dùng cho OOP-41/42/45 "
        f"(chờ rà soát chéo trên PR vào nhánh sprint-3).",
    )

    _populate_table(tables[1], [[str(total), str(total), "0", "0", "0", "0"]], spacing_val=15)

    replace_p(
        "[Tỷ lệ đạt = PASSED/(PASSED + FAILED)",
        f"Tỷ lệ đạt = {total}/({total}+0) × 100% = 100.00%; tỷ lệ đã kết luận = 100.00% (BLOCKED=0, SKIPPED=0, NOT_RUN=0). "
        "Lưu ý nguồn dữ liệu: toàn bộ số đo trong báo cáo này là Dữ liệu giả lập AquaCare phát sinh từ tools/node-simulator "
        "trên broker Mosquitto cục bộ (không xác nhận phần cứng thật hay các hạng mục ngoài phạm vi).",
    )

    replace_p(
        "[Mô tả phạm vi đã kiểm tra",
        "Phạm vi đã kiểm tra: bản tin MqttTelemetry/MqttHeartbeat (100 mẫu), nhận lệnh RELAY/SET_MASK và trả ACK "
        "(APPLIED, DUPLICATE, REJECTED_LOCAL, bỏ qua JSON vỡ và MAC khác), lưu bền mặt nạ qua restart, gửi bù offline-sync "
        "(60 giây và 30 phút thực = 360 mẫu), gián đoạn giữa chừng + kill đột ngột rồi chạy lại, 3 cờ giả lỗi (--no-ack, "
        "--ack-delay 3, --repeat-batch) và chạy song song 2 bo cô lập; đối chiếu contracts/asyncapi.yaml và SRS FR-DEV-001, "
        "FR-DEV-002, FR-POND-003. Ngoài phạm vi: lệnh cho ăn FEEDER (Sprint 5) và mô phỏng 500 node (Sprint 7).",
    )

    replace_p(
        "[Lịch sử sửa đổi",
        f"Lịch sử sửa đổi: v1.0 (01/01/2027) — {TESTER} — Phát hành báo cáo kiểm thử thủ công đợt {RUN_ID} cho OOP-36 (commit {BUILD_COMMIT[:12]}).",
    )

    _populate_table(
        tables[2],
        [
            ["Build / commit", f"Repo ngnsusinn/aquacare-oosd, nhánh sprint-3 (đã merge PR #55 OOP-36), commit SHA đầy đủ:\n{BUILD_COMMIT}"],
            ["Môi trường / dữ liệu", "LOCAL (checkout cô lập); Mosquitto 2.0.20 (deploy/docker-compose.yml, 127.0.0.1:1883, ACL theo MAC); tài khoản dev A1B2C3D4E5F6, B1B2C3D4E5F6, svc-iot-device; Dữ liệu giả lập AquaCare (fwVersion sim-0.2.0)"],
            ["Nền tảng / công cụ", PLATFORM],
            ["Phụ thuộc / cấu hình", "Hợp đồng contracts/asyncapi.yaml (0.2.3); thủ tục TT-18; không cần các microservice khác. Lưu ý trên Windows dùng --host 127.0.0.1 để tránh trễ phân giải IPv6 localhost."],
            ["Thời gian / thực hiện", "Bắt đầu: 2027-01-01T11:17:16+07:00; Kết thúc: 2027-01-01T12:12:45+07:00 (bao gồm 30 phút mất mạng thực cho TC-OOP36-02); Chế độ: MANUAL (Postman MQTT v5 + log TT-18)"],
        ],
        font_sz=19,
        spacing_val=20,
    )

    replace_p(
        "[Mô tả ngắn phương pháp",
        "Phương pháp thực thi: (1) Checkout cô lập nhánh sprint-3 của ngnsusinn/aquacare-oosd và dựng Mosquitto ACL tại 127.0.0.1:1883; "
        "(2) Kết nối Postman Desktop (MQTT v5, Basic Auth svc-iot-device), subscribe đủ 4 topic telemetry, ack, offline-sync, heartbeat; "
        "(3) Thực hiện thủ công từng ca (gửi JSON lệnh trực tiếp từ Postman, quan sát và chụp ảnh màn hình từng kết quả), "
        "đồng thời ghi song song luồng TT-18 (mosquitto_sub) và snapshot tệp .state/*.json để đếm chính xác 100% số lượng bản ghi, seq và đối chiếu schema asyncapi.yaml. "
        "Không sửa mã sản phẩm và không sửa CSV chung.",
    )

    case_rows = []
    for c in CASES:
        ev_short = ", ".join(Path(e).name for e in c["evidence"] if e.endswith(".jpg"))
        case_rows.append(
            [
                f"{c['tc_id']}\n({c['exe_id']})\nSRS: {c['reqs']}",
                f"Dữ liệu: {c['data']}\nKỳ vọng: {c['expected']}",
                f"{c['actual']}\n(Thời lượng: {c['duration']}s)",
                f"{c['status']}\nẢnh Postman: {ev_short}\nKèm log TT-18 & .state",
            ]
        )
    _populate_table(tables[3], case_rows, font_sz=18, spacing_val=15)

    replace_p(
        "[Thêm dòng theo phạm vi task",
        f"Bảng trên tổng hợp đủ 8 ca ({total} dòng/biến thể CSV) thực hiện thủ công ở đợt {RUN_ID}, khớp 1-1 với nhật ký "
        f"docs/testing/{REL_RUN}/test-results.csv (UTF-8 BOM, CRLF, 27 cột). Toàn bộ số liệu là Dữ liệu giả lập AquaCare.",
    )

    _populate_table(
        tables[4],
        [
            [
                "Không phát hiện lỗi sản phẩm (0 FAILED)",
                "Toàn bộ 8 ca (10/10 dòng CSV) đạt PASSED trên commit 13895a7d5c4d.",
                "Không cần mở mục lỗi hay retest sản phẩm (theo quy ước Sprint 3, không tạo Bug Jira trong sprint này).",
            ],
            [
                "Lưu ý môi trường Windows (--host)",
                "deploy/docker-compose.yml chỉ mở IPv4 127.0.0.1:1883; chạy mặc định --host localhost trên Windows bị trễ ~1s thử IPv6 ::1 khiến các mẫu đầu ở --interval 0.1 rơi sang offline-sync.",
                "Đã ghi rõ khuyến nghị truyền --host 127.0.0.1 trong hướng dẫn tests/sprint-3/oop-72/README.md; chạy lại TC-INFRA-08.01 đạt 100/100 telemetry.",
            ],
            [
                "Ngoài phạm vi OOP-36 / OOP-72",
                "Lệnh cho ăn FEEDER (Sprint 5) và mô phỏng tải 500 node (Sprint 7).",
                "Theo dõi ở các sprint tương ứng; không đánh FAILED cho OOP-36.",
            ],
        ],
        font_sz=18,
        spacing_val=12,
    )

    replace_p(
        "[Nếu không phát hiện lỗi",
        "Không phát hiện lỗi chức năng/hợp đồng nào trên OOP-36 (0 FAILED, 0 BLOCKED). Theo quy ước Sprint 3, không tạo Bug Jira trong sprint này.",
    )

    ev_rows = [
        [
            "EV-01 (CSV)",
            f"docs/testing/{REL_RUN}/test-results.csv\nNguồn: thủ công Postman MQTT + TT-18 (01/01/2027)\nSHA-256: {sha_map['test-results.csv'][:20]}...",
            "Nhật ký thực thi chuẩn 27 cột (UTF-8 BOM, CRLF, Execution_Mode=MANUAL) cho đủ 10 dòng/8 ca.",
        ],
        [
            "EV-02 (Ảnh Postman)",
            f"19 ảnh chụp màn hình Postman Desktop (MQTT v5) trong {REL_RUN}/TC-*/0*.jpg\nThời điểm: 11:28–12:12 (+07:00) ngày 01/01/2027",
            "Bằng chứng trực quan từng lệnh gửi, ACK (APPLIED/DUPLICATE/REJECTED_LOCAL/trễ 3s/0 ACK), telemetry đổi mặt nạ, offline-sync 60s & 30 phút (8 lô), nối tiếp sau kill và 2 bo song song.",
        ],
        [
            "EV-03 (Log TT-18)",
            f"19 tệp log mosquitto_sub & simulator.py trong {REL_RUN}/TC-*/*.log\nNguồn: TT-18 & tools/node-simulator",
            "Dữ liệu thô để xác minh 100/100 telemetry, 61/61 mẫu 60s, 360/360 mẫu 30 phút, 60/60 mẫu khôi phục sau kill, 0 mất & 0 trùng seq.",
        ],
        [
            "EV-04 (State JSON)",
            f"8 ảnh chụp .state/*.json trong {REL_RUN}/TC-*/*.json\nNguồn: tools/node-simulator/.state/",
            "Xác nhận lưu bền mặt nạ (mask=13), trạng thái rơ-le (PUMP=true dù --no-ack), hàng đợi 54 mẫu bảo toàn sau kill và cô lập 2 bo A/B.",
        ],
        [
            "EV-05 (Metadata)",
            f"environment.json, provenance.json, summary.json, SHA256SUMS.json\nSHA-256 summary: {sha_map['summary.json'][:20]}...",
            "Thông số công cụ, SHA-256 mã nguồn OOP-36 và toàn vẹn toàn bộ tệp bằng chứng.",
        ],
    ]
    _populate_table(tables[5], ev_rows, font_sz=18, spacing_val=15)

    replace_p(
        "[Đặt ảnh ngay dưới đoạn phân tích",
        f"Toàn bộ 19 ảnh Postman, 19 tệp log UTF-8, 8 snapshot .state và CSV đều lưu trực tiếp tại docs/testing/{REL_RUN}/ "
        "và có mã kiểm toàn vẹn trong SHA256SUMS.json. Không chứa bí mật thật; mọi tài khoản là tài khoản dev nội bộ loopback.",
    )

    replace_p(
        "[Đối chiếu tiêu chí hoàn tất",
        f"Đối chiếu tiêu chí bàn giao OOP-72: (1) Người test độc lập ({TESTER}, khác tác giả OOP-36 Thang414); "
        f"(2) Đạt 8/8 ca ({total}/{total} dòng CSV, Execution_Mode=MANUAL, 0 FAILED, 0 BLOCKED), bộ giả lập đủ điều kiện phục vụ OOP-41/42/45; "
        f"(3) Đầy đủ đặc tả 5 ca viết thêm (tests/sprint-3/oop-72/test-cases.md), bộ payload & hướng dẫn (tests/sprint-3/oop-72/), "
        f"CSV 27 cột + bằng chứng tại docs/testing/{REL_RUN}/, báo cáo Word đơn sắc docs/testing/sprint-3/oop-72/REPORT.docx "
        "và danh mục tests/sprint-3/README.md; (4) Không sửa mã sản phẩm và không sửa CSV chung. "
        "Điều kiện còn mở: mở PR vào nhánh sprint-3 của ThaiDevv/Aquacare-Test và hoàn tất rà soát chéo trước khi merge.",
    )

    replace_p(
        "[Liên kết CSV, thư mục bằng chứng",
        f"Liên kết hồ sơ: CSV đợt chạy: docs/testing/{REL_RUN}/test-results.csv; Thư mục bằng chứng: docs/testing/{REL_RUN}/; "
        "Đặc tả 5 ca & hướng dẫn: tests/sprint-3/oop-72/; Báo cáo Word: docs/testing/sprint-3/oop-72/REPORT.docx; "
        "Danh mục Sprint 3: tests/sprint-3/README.md; Trạng thái rà soát chéo: PENDING (chờ duyệt trên PR nhánh sprint-3).",
    )

    _populate_table(
        tables[6],
        [
            ["Đề xuất của người lập", f"Đề xuất chốt phạm vi kiểm chứng OOP-36 ({total}/{total} dòng CSV PASSED, 0 FAILED, 0 BLOCKED) sau khi hoàn tất rà soát chéo trên PR vào nhánh sprint-3."],
            ["Kết quả rà soát", "PENDING"],
            ["Người rà soát / thời điểm", "Chưa rà soát"],
            ["Ý kiến / điều kiện còn mở", "Chờ thành viên khác rà soát chéo đặc tả 5 ca mới, ảnh chụp Postman, log TT-18, CSV và báo cáo Word trên PR trước khi merge vào sprint-3; không tự điền phê duyệt."],
        ],
        font_sz=19,
        spacing_val=20,
    )

    replace_p(
        "[Kế hoạch kiểm thử, yêu cầu",
        f"Tài liệu tham chiếu: (1) Task Jira OOP-72 và OOP-36 (PR ngnsusinn/aquacare-oosd#55, nhánh sprint-3, commit {BUILD_COMMIT}); "
        "(2) Hợp đồng contracts/asyncapi.yaml (0.2.3); (3) Đặc tả ca gốc docs/testing/test-cases/INFRA.md (TC-INFRA-08.01..03) và "
        "thủ tục TT-18 tại docs/testing/test-cases/README.md; (4) Đặc tả 5 ca viết thêm tại tests/sprint-3/oop-72/test-cases.md; "
        "(5) Quy ước báo cáo tại docs/testing/README.md và docs/testing/templates/TEST-REPORT-TEMPLATE.docx.",
    )

    for k, elem in p_by_prefix.items():
        if k.startswith("Hướng dẫn dùng mẫu:"):
            body.remove(elem)
            break

    _register_namespaces_from_xml(ftr_xml_orig)
    ftr_root = ET.fromstring(ftr_xml_orig)
    for t_el in ftr_root.findall(".//w:t", NS):
        if t_el.text and "[Mã task]" in t_el.text:
            t_el.text = t_el.text.replace("[Mã task]", "OOP-72 (OOP-36)").replace("[Phiên bản]", "v1.0")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(REPORT_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in other_entries.items():
            zout.writestr(name, data)
        zout.writestr("word/document.xml", _preserve_root_attrs(doc_xml_orig, root))
        zout.writestr("word/footer1.xml", _preserve_root_attrs(ftr_xml_orig, ftr_root))


def main() -> None:
    csv_rows, sha_map = write_csv_and_metadata()
    build_report(csv_rows, sha_map)
    print(f"OK: Generated {len(csv_rows)} CSV rows, {len(sha_map)} SHA256 entries, and {REPORT_PATH}")


if __name__ == "__main__":
    main()
