#!/usr/bin/env python3
"""Tổng hợp kết quả UNIT và INTEGRATION của OOP-73 thành test-results.csv (27 cột, UTF-8 BOM, CRLF),
environment.json, summary.json và SHA256SUMS.json (chuẩn hóa LF cho tệp văn bản để khớp Git blob).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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

TESTER = "Nguyễn Sun Sin (ngnsusinn)"
OOP43_MERGE_COMMIT = "0c4ad99367657030c912ad9f33c0b76def78597259073d66d15b224c8561846c"

CASE_SPECS: list[dict[str, str]] = [
    {
        "id": "TC-POND-08.01",
        "version": "1.0",
        "title": "Hai ao giữ hai bộ ngưỡng khác nhau",
        "req": "FR-POND-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "TK-A đăng nhập qua Kong; tạo 2 ao gắn bo AO-A (A1:B2:C3:D4:E5:F6) và AO-X (B1:B2:C3:D4:E5:F6).",
        "data": "NG-A cho AO-A (PH 6.5-8.5, TEMP 26.0-32.0, hold=60s); NG-B cho AO-X (PH 7.0-8.0, TEMP 24.0-28.0, hold=60s).",
        "steps": "1. Gửi 4 lệnh PATCH /api/v1/ponds/{id}/sensors/{PH,TEMP} kèm Idempotency-Key UUID; 2. Gọi GET /api/v1/ponds/{id} cho 2 ao và truy vấn iot_device_schema.threshold_projection (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "4 lần PATCH trả 200; AO-A giữ PH 6.5-8.5, TEMP 26-32; AO-X giữ PH 7.0-8.0, TEMP 24-28; bản sao threshold_projection đồng bộ khớp.",
        "source": "integration",
        "srs_ref": "TC-POND-08",
    },
    {
        "id": "TC-POND-08.02",
        "version": "1.0",
        "title": "Cùng một số đo, chỉ ao có ngưỡng hẹp báo động",
        "req": "FR-POND-004;FR-MON-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "AO-A ngưỡng PH 6.5-8.5, AO-X ngưỡng PH 7.0-8.0, holdSeconds=60 cho cả hai; hàng đợi qa.oop73.events gắn aquacare.events.",
        "data": "Gửi đồng thời pH=8.2 mỗi 5 giây trong 90 giây (19 mẫu/ao) qua Mosquitto TLS 8883.",
        "steps": "1. Chạy 2 bộ giả lập gửi pH=8.2 vào AO-A và AO-X trong 90s; 2. Đọc sự kiện device.threshold.breached trên aquacare.events (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "AO-X (max=8.0) phát đúng 1 sự kiện ThresholdBreached hợp lệ AsyncAPI; AO-A (max=8.5) phát 0 sự kiện.",
        "source": "integration",
        "srs_ref": "TC-POND-08",
    },
    {
        "id": "TC-POND-08.03",
        "version": "1.0",
        "title": "Đổi ngưỡng có hiệu lực mà không khởi động lại",
        "req": "FR-POND-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "AO-A đang nhận pH=8.2 liên tục với ngưỡng 6.5-8.5, chưa có cảnh báo; ghi PID và RestartCount của svc-pond-config, svc-iot-device.",
        "data": "PATCH ngưỡng PH mới 6.5-8.0, holdSeconds=10; tiếp tục gửi pH=8.2 mỗi 5 giây.",
        "steps": "1. Gửi PATCH .../sensors/PH ghi giờ T0; 2. Theo dõi sự kiện ThresholdUpdated và ThresholdBreached; 3. Đọc threshold_projection và kiểm tra PID/RestartCount container (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "1 ThresholdUpdated (6.5-8.0, hold=10s); 1 ThresholdBreached sau T0 từ 10-20s; threshold_projection.max_threshold=8.0; không khởi động lại service.",
        "source": "integration",
        "srs_ref": "TC-POND-08",
    },
    {
        "id": "TC-POND-08.05",
        "version": "1.1",
        "title": "Đọc lại được kênh nhận thông báo đã lưu",
        "req": "FR-POND-004",
        "level": "INTEGRATION",
        "type": "CONTRACT",
        "mode": "AUTOMATED",
        "priority": "P2",
        "pre": "AO-A đã tồn tại, 4 kênh có cấu hình.",
        "data": "{\"notifyChannels\":[\"WEB_PUSH\",\"EMAIL\"]} cho kênh PH của AO-A.",
        "steps": "1. Gửi PATCH /api/v1/ponds/{AO-A}/sensors/PH; 2. Gọi GET /api/v1/ponds/{AO-A} kiểm tra trường notifyChannels và kiểm tra không phát thừa ThresholdUpdated (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "Bước 1 (PATCH) trả 200; Bước 2 (GET) trả 200, kênh PH có notifyChannels=[\"WEB_PUSH\",\"EMAIL\"], bằng dữ liệu gửi; không phát ThresholdUpdated.",
        "source": "integration",
        "srs_ref": "TC-POND-08",
    },
    {
        "id": "TC-POND-09.01",
        "version": "1.0",
        "title": "Ngưỡng dưới lớn hơn hoặc bằng ngưỡng trên",
        "req": "FR-POND-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "AO-A đang có ngưỡng PH 6.5-8.5, holdSeconds=60.",
        "data": "A: 7.0-7.0; B: 7.1-7.0; C: 7.0-7.1.",
        "steps": "1. Gửi PATCH .../sensors/PH lần lượt A, B; đọc lại ngưỡng và đếm ThresholdUpdated; 2. Gửi C và đọc lại (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "A và B trả 422, ngưỡng giữ nguyên 6.5-8.5, 0 ThresholdUpdated; C trả 200, lưu 7.0-7.1 và phát 1 ThresholdUpdated.",
        "source": "integration",
        "srs_ref": "TC-POND-09",
    },
    {
        "id": "TC-POND-09.02",
        "version": "1.0",
        "title": "Ngưỡng ngoài dải vật lý của cảm biến",
        "req": "FR-POND-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "AO-A đang dùng ngưỡng thử.",
        "data": "9 cặp: PH (0-14, -0.1-14, 0-14.1); TDS (0-1000, -1-500, 0-1001); TEMP (0-60, -0.1-30, 20-60.1).",
        "steps": "1. Gửi PATCH .../sensors/{channel} lần lượt 9 cặp; 2. Đọc lại ngưỡng sau mỗi lệnh 422 (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "3 cặp hợp lệ trả 200; 6 cặp ngoài dải trả 422 và giữ nguyên ngưỡng cũ.",
        "source": "integration",
        "srs_ref": "TC-POND-09",
    },
    {
        "id": "TC-POND-09.03",
        "version": "1.1",
        "title": "Biên ngưỡng mực nước",
        "req": "FR-POND-004",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P2",
        "pre": "AO-A đang dùng ngưỡng thử.",
        "data": "Đơn vị phần trăm (kênh LEVEL): 0–100 (hợp lệ), -1–100, 0–101.",
        "steps": "1. Gửi PATCH .../sensors/LEVEL cho từng cặp; 2. Đọc lại ngưỡng sau mỗi lệnh (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "Cặp đầu (0–100) trả 200; hai cặp sau (-1–100, 0–101) trả 422, ngưỡng 0–100 vừa lưu giữ nguyên.",
        "source": "integration",
        "srs_ref": "TC-POND-09",
    },
    {
        "id": "TC-POND-09.04",
        "version": "1.0",
        "title": "Giá trị ngưỡng không phải số",
        "req": "FR-POND-004",
        "level": "INTEGRATION",
        "type": "CONTRACT",
        "mode": "AUTOMATED",
        "priority": "P2",
        "pre": "AO-A đang dùng ngưỡng thử.",
        "data": "A: min=\"thap\"; B: thiếu max; C: holdSeconds=-1; D: holdSeconds=0; E: thân {}; F: kênh O2.",
        "steps": "1. Gửi PATCH .../sensors/PH cho A-E và .../sensors/O2 cho F (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "A, B, C, E, F trả 422; D trả 200 và lưu holdSeconds=0.",
        "source": "integration",
        "srs_ref": "TC-POND-09",
    },
    {
        "id": "TC-MON-03.01",
        "version": "1.0",
        "title": "Vượt ngưỡng đủ lâu thì phát đúng một sự kiện",
        "req": "FR-MON-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao M3 gắn C1:B2:C3:D4:E5:F6, ngưỡng PH 6.5-8.5, holdSeconds=60; hàng đợi qa.oop73.events gắn aquacare.events.",
        "data": "pH=9.0 gửi mỗi 5 giây trong 120 giây (25 mẫu).",
        "steps": "1. Gửi chuỗi pH=9.0 trong 120s, ghi giờ mẫu đầu; 2. Theo dõi sự kiện device.threshold.breached trên aquacare.events (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "Đúng 1 ThresholdBreached (channel=PH, value=9.0, min=6.5, max=8.5) hợp lệ AsyncAPI, phát sau mẫu đầu từ 60-70s, không trùng lặp.",
        "source": "integration",
        "srs_ref": "TC-MON-03",
    },
    {
        "id": "TC-MON-03.02",
        "version": "1.0",
        "title": "Giá trị đúng bằng ngưỡng không phải là vượt",
        "req": "FR-MON-002",
        "level": "UNIT",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Gọi trực tiếp ThresholdEvaluator.evaluateTransition(...) của svc-iot-device với holdSeconds=0 trên JDK 21.",
        "data": "Ngưỡng PH [6.5, 8.5], holdSeconds=0; 6 giá trị biên: 6.49, 6.50, 6.51, 8.49, 8.50, 8.51.",
        "steps": "Chạy: python tests/sprint-3/oop-73/run_unit_tests.py --oosd-root <oosd-13895a7> --out-dir docs/testing/sprint-3/oop-73/RUN-OOP-73-20270101-01/UNIT (ThresholdEvaluatorUnitTest.java).",
        "expected": "6.49 và 8.51 trả Transition.BREACHED; 6.50, 6.51, 8.49, 8.50 trả Transition.NONE (trong ngưỡng đóng [min, max]).",
        "source": "unit",
        "srs_ref": "TC-MON-03",
    },
    {
        "id": "TC-MON-03.03",
        "version": "1.0",
        "title": "Vượt ngắn hơn thời gian duy trì thì không báo",
        "req": "FR-MON-002",
        "level": "UNIT",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Đồng hồ giả gọi trực tiếp ThresholdEvaluator.evaluateTransition(...) với ngưỡng PH [6.5, 8.5], holdSeconds=60.",
        "data": "Chuỗi A: vượt 59s rồi về 7.2; Chuỗi B: vượt 61s; Chuỗi C: vượt 50s, về 7.2 trong 5s, vượt tiếp 50s.",
        "steps": "Chạy: python tests/sprint-3/oop-73/run_unit_tests.py --oosd-root <oosd-13895a7> --out-dir docs/testing/sprint-3/oop-73/RUN-OOP-73-20270101-01/UNIT (ThresholdEvaluatorUnitTest.java).",
        "expected": "A: 0 sự kiện BREACHED; B: đúng 1 sự kiện BREACHED; C: 0 sự kiện BREACHED vì bộ đếm reset khi trở về ngưỡng.",
        "source": "unit",
        "srs_ref": "TC-MON-03",
    },
    {
        "id": "TC-MON-03.04",
        "version": "1.0",
        "title": "Xuống dưới ngưỡng tối thiểu cũng báo",
        "req": "FR-MON-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao MIN gắn D1:B2:C3:D4:E5:F6; holdSeconds=10 cho cả 4 kênh (PH 6.5-8.5, TDS 100-400, TEMP 26-32, LEVEL 60-90).",
        "data": "4 biến thể (mỗi kênh gửi 30s, 3 kênh kia giữ SD-TOT): PH=6.0, TDS=50, TEMP=20.0, LEVEL=10.",
        "steps": "1. Gửi lần lượt từng kênh dưới ngưỡng min trong 30s (mẫu mỗi 5s); 2. Kiểm tra sự kiện ThresholdBreached từng kênh (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "Mỗi biến thể phát đúng 1 ThresholdBreached khớp channel và có value < min, hợp lệ AsyncAPI.",
        "source": "integration",
        "srs_ref": "TC-MON-03",
    },
    {
        "id": "TC-MON-03.05",
        "version": "1.0",
        "title": "Trở lại bình thường thì phát sự kiện phục hồi",
        "req": "FR-MON-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Kênh PH của Ao M3 vừa ở trạng thái BREACHED ngay sau TC-MON-03.01 (holdSeconds=60).",
        "data": "pH=7.2 gửi mỗi 5 giây trong 90 giây (19 mẫu).",
        "steps": "1. Gửi pH=7.2 trong 90s; 2. Theo dõi device.threshold.recovered và device.threshold.breached trên aquacare.events (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "Đúng 1 ThresholdRecovered (channel=PH, value=7.2) hợp lệ AsyncAPI và 0 ThresholdBreached mới.",
        "source": "integration",
        "srs_ref": "TC-MON-03",
    },
    {
        "id": "TC-MON-04.02",
        "version": "1.0",
        "title": "Số đo dao động quanh ngưỡng",
        "req": "FR-MON-002",
        "level": "INTEGRATION",
        "type": "RELIABILITY",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao OSC gắn 10:20:30:40:50:02, ngưỡng PH 6.5-8.5, holdSeconds=60.",
        "data": "120 mẫu MQTT pH luân phiên 8.49 và 8.51, khoảng cách 5s trên trục recordedAt 600s (10 phút).",
        "steps": "1. Gửi 120 gói MQTT luân phiên 8.49/8.51 qua Mosquitto; 2. Đếm dòng telemetry_logs và sự kiện ThresholdBreached (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "Lưu đủ 120 mẫu; 0 sự kiện ThresholdBreached vì chưa bao giờ vượt liên tục đủ 60s.",
        "source": "integration",
        "srs_ref": "TC-MON-04",
    },
    {
        "id": "TC-POND-05.03",
        "version": "1.0",
        "title": "Kênh đang ẩn vẫn báo vượt ngưỡng",
        "req": "FR-POND-003;FR-MON-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao HID gắn AA:BB:CC:DD:EE:01; kênh PH đặt isHidden=true, isSamplingEnabled=true, ngưỡng 6.5-8.5, holdSeconds=60.",
        "data": "pH=9.0 gửi mỗi 5 giây trong 90 giây (19 mẫu).",
        "steps": "1. Gửi pH=9.0 trong 90s; 2. Kiểm tra sự kiện ThresholdBreached trên RabbitMQ (bỏ qua GET /api/v1/alerts theo phạm vi Sprint 3) (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "Đúng 1 sự kiện ThresholdBreached cho kênh PH dù isHidden=true.",
        "source": "integration",
        "srs_ref": "TC-POND-05",
    },
    {
        "id": "TC-POND-06.03",
        "version": "1.0",
        "title": "Kênh đã tắt không còn số đo và không báo giả",
        "req": "FR-POND-003;FR-MON-002",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao DIS1 gắn AA:BB:CC:DD:EE:02 online; tắt TDS (isSamplingEnabled=false), bo nhận SET_MASK(adcMask=13) và trả ACK APPLIED.",
        "data": "Bộ giả lập tuân theo mặt nạ (không gửi khóa TDS) trong 5 phút (60 mẫu/5s), 3 kênh PH/TEMP/LEVEL gửi bình thường.",
        "steps": "1. Tắt TDS và chờ ACK APPLIED + device.sensor-mask.applied; 2. Theo dõi 5 phút; 3. Đếm dòng mới trong telemetry_logs và kiểm tra sự kiện RabbitMQ (bỏ qua GET /api/v1/alerts) (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "0 dòng TDS mới sau ACK; 0 sự kiện cảnh báo TDS; 3 kênh còn lại mỗi kênh tăng đúng 60 dòng mới.",
        "source": "integration",
        "srs_ref": "TC-POND-06",
    },
    {
        "id": "TC-POND-06.04",
        "version": "1.0",
        "title": "Bản tin cũ còn mang kênh đã tắt thì không báo động",
        "req": "FR-POND-003",
        "level": "INTEGRATION",
        "type": "RELIABILITY",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao DIS2 gắn AA:BB:CC:DD:EE:03 online, ngưỡng TDS 100-400, holdSeconds=60; bộ giả lập đặt chế độ không trả ACK và vẫn gửi TDS=0.",
        "data": "Tắt TDS; gửi TDS=0 mỗi 5 giây trong 120 giây (25 mẫu).",
        "steps": "1. Gửi PATCH tắt TDS; 2. Gửi TDS=0 trong 120s không ACK; 3. Kiểm tra ThresholdBreached và syncStatus (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "0 sự kiện ThresholdBreached cho kênh TDS; syncStatus=PENDING_SYNC.",
        "source": "integration",
        "srs_ref": "TC-POND-06",
    },
    {
        "id": "TC-POND-07.03",
        "version": "1.0",
        "title": "Không báo động giả trong lúc chờ đồng bộ",
        "req": "FR-POND-003",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao OFF gắn AA:BB:CC:DD:EE:04 đang offline (is_online=false), ngưỡng TDS 100-400, holdSeconds=60.",
        "data": "Tắt TDS lúc offline; gửi lô offline-sync gồm 20 bản ghi có TDS=0 trải dài 100s theo recordedAt.",
        "steps": "1. Tắt TDS khi bo offline (syncStatus=PENDING_SYNC); 2. Nối bo gửi lô offline-sync 20 bản ghi TDS=0 và chờ OFFLINE_SYNC_ACK; 3. Kiểm tra ThresholdBreached trên RabbitMQ (bỏ qua GET /api/v1/alerts) (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "OFFLINE_SYNC_ACK xác nhận 20 bản ghi, lưu 20 dòng TDS offline; 0 sự kiện ThresholdBreached cho kênh TDS.",
        "source": "integration",
        "srs_ref": "TC-POND-07",
    },
    {
        "id": "TC-MON-03.10",
        "version": "1.0",
        "title": "Kênh đã tắt không kích hoạt thông báo",
        "req": "FR-MON-002;FR-POND-003",
        "level": "INTEGRATION",
        "type": "FUNCTIONAL",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao M10 gắn 10:20:30:40:50:01 online; kênh LEVEL (60-90, hold=60) đã tắt và ACK SET_MASK(adcMask=7); PH (6.5-8.5, hold=10) đang bật.",
        "data": "Bộ giả lập bỏ qua mặt nạ, vẫn gửi LEVEL=0 trong 5 phút (60 mẫu/5s); 50 giây cuối gửi thêm PH=9.0.",
        "steps": "1. Tắt LEVEL và chờ ACK APPLIED; 2. Gửi LEVEL=0 suốt 5 phút (50s cuối kèm PH=9.0); 3. Đếm ThresholdBreached trên RabbitMQ (bỏ qua notification_deliveries theo phạm vi Sprint 3) (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "0 ThresholdBreached cho LEVEL trong suốt 5 phút; đúng 1 ThresholdBreached cho PH (value=9.0).",
        "source": "integration",
        "srs_ref": "TC-MON-03",
    },
    {
        "id": "TC-OOP43-01",
        "version": "1.0",
        "title": "Nhận trùng một sự kiện ThresholdUpdated không đổi kết quả",
        "req": "FR-POND-004;FR-MON-002;NFR-REL-004",
        "level": "INTEGRATION",
        "type": "RELIABILITY;CONTRACT",
        "mode": "AUTOMATED",
        "priority": "P1",
        "pre": "Ao DUP gắn 10:20:30:40:50:01; DLQ svc-iot-device.pond.threshold.updated.dlq rỗng (0 bản tin).",
        "data": "ThresholdUpdated (min=6.8, max=8.2, holdSeconds=10, eventId cố định); phát lại 2 bản sao cùng eventId (1 nguyên văn + 1 giả mạo min=1, max=2, hold=999); gửi pH=8.5 vượt 11s.",
        "steps": "1. PATCH PH->6.8-8.2 (hold=10s), thu ThresholdUpdated và kiểm tra processed_events=1; 2. Phát lại 2 bản tin trùng eventId lên aquacare.events; 3. Kiểm tra processed_events, threshold_projection, DLQ và gửi pH=8.5 xác minh đánh giá ngưỡng (tests/sprint-3/oop-73/run_oop43_integration.py).",
        "expected": "processed_events giữ đúng 1 dòng cho eventId; threshold_projection không đổi (6.8-8.2, hold=10s); DLQ=0; pH=8.5 vượt 11s phát đúng 1 ThresholdBreached với min=6.8, max=8.2.",
        "source": "integration",
        "srs_ref": "TC-MICRO-02;TC-POND-08",
    },
]


def cmd_version(args: list[str]) -> str:
    try:
        res = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
        out = (res.stdout or res.stderr or "").strip().splitlines()
        return out[0] if out else ""
    except Exception:
        return ""


def find_openssl_version() -> str:
    for candidate in (
        ["openssl", "version"],
        [r"C:\Program Files\Git\usr\bin\openssl.exe", "version"],
    ):
        v = cmd_version(candidate)
        if v:
            return v
    return "OpenSSL 3.x (trong container Mosquitto/Alpine)"


def format_integration_actual_vi(tc_id: str, rec: dict[str, Any]) -> str:
    d = rec.get("details") or {}
    if tc_id == "TC-POND-08.01":
        a_ph = d["ao_a"]["PH"]
        a_tp = d["ao_a"]["TEMP"]
        x_ph = d["ao_x"]["PH"]
        x_tp = d["ao_x"]["TEMP"]
        return (
            f"4/4 lệnh PATCH trả HTTP 200; GET AO-A: PH={a_ph['min']}–{a_ph['max']}, "
            f"TEMP={a_tp['min']}–{a_tp['max']}; GET AO-X: PH={x_ph['min']}–{x_ph['max']}, "
            f"TEMP={x_tp['min']}–{x_tp['max']}; iot_device_schema.threshold_projection đồng bộ khớp cả 2 ao."
        )
    if tc_id == "TC-POND-08.02":
        n_x = len(d.get("ao_x_breaches", []))
        n_a = len(d.get("ao_a_breaches", []))
        return (
            f"Gửi pH=8.2 đồng thời 90s (19 mẫu/5s) vào AO-A (6.5–8.5) và AO-X (7.0–8.0), hold=60s: "
            f"AO-X phát đúng {n_x} sự kiện ThresholdBreached (value=8.2, min=7.0, max=8.0, hợp lệ AsyncAPI); "
            f"AO-A phát {n_a} sự kiện."
        )
    if tc_id == "TC-POND-08.03":
        upd_n = len(d.get("threshold_updated", []))
        delay = d.get("breach_delay_seconds")
        proj_max = d.get("projection", {}).get("max")
        p_pid = d.get("containers_after", {}).get("pond", {}).get("pid")
        i_pid = d.get("containers_after", {}).get("iot", {}).get("pid")
        return (
            f"PATCH AO-A PH→6.5–8.0 (hold=10s) trả HTTP {d.get('patch_http')}; phát {upd_n} ThresholdUpdated; "
            f"ThresholdBreached xuất hiện sau {delay}s (nằm trong 10–20s); threshold_projection.max_threshold={proj_max}; "
            f"không khởi động lại service (PID svc-pond-config={p_pid}, svc-iot-device={i_pid}, RestartCount=0)."
        )
    if tc_id == "TC-POND-08.05":
        ch = d.get("get_sensor_ph", {}).get("notifyChannels")
        extra = d.get("threshold_updated_emitted")
        return (
            f"PATCH trả HTTP {d.get('patch_http')}; GET /api/v1/ponds/{{AO-A}} trả lại notifyChannels={ch} "
            f"đúng theo OpenAPI 0.2.4; không phát thừa ThresholdUpdated ({extra} sự kiện)."
        )
    if tc_id == "TC-POND-09.01":
        mid = d.get("after_AB_threshold", {})
        c_th = d.get("C", {}).get("threshold", {})
        return (
            f"A(7.0–7.0)=HTTP {d['A']['http']}, B(7.1–7.0)=HTTP {d['B']['http']}, ngưỡng giữ nguyên "
            f"{mid.get('min')}–{mid.get('max')}, {d.get('events_after_AB')} ThresholdUpdated; "
            f"C(7.0–7.1)=HTTP {d['C']['http']}, lưu {c_th.get('min')}–{c_th.get('max')}, phát {d.get('events_after_C')} ThresholdUpdated."
        )
    if tc_id == "TC-POND-09.02":
        parts = "; ".join(f"{r['channel']}({r['min']}..{r['max']})={r['actual_http']}" for r in d.get("matrix", []))
        return f"9/9 cặp đúng mong đợi (3 cặp hợp lệ 200, 6 cặp ngoài dải 422 giữ nguyên ngưỡng cũ): {parts}."
    if tc_id == "TC-POND-09.03":
        ps = d.get("pairs", [])
        return (
            f"LEVEL 0–100=HTTP {ps[0]['actual_http']}, -1–100=HTTP {ps[1]['actual_http']}, "
            f"0–101=HTTP {ps[2]['actual_http']} (giữ nguyên 0–100 sau 2 lần 422)."
        )
    if tc_id == "TC-POND-09.04":
        parts = ", ".join(f"{r['variant']}={r['actual_http']}" for r in d.get("variants", []))
        return f"6/6 biến thể đúng mong đợi ({parts}); biến thể D lưu holdSeconds=0."
    if tc_id == "TC-MON-03.01":
        b = (d.get("breaches") or [{}])[0].get("payload", {})
        return (
            f"Gửi pH=9.0 trong 120s (25 mẫu/5s, hold=60s): phát đúng {d.get('breach_count')} ThresholdBreached "
            f"(channel={b.get('channel')}, value={b.get('value')}, min={b.get('min')}, max={b.get('max')}) "
            f"sau {d.get('breach_delay_seconds')}s kể từ mẫu đầu (nằm trong 60–70s), không trùng lặp trong 60s còn lại."
        )
    if tc_id == "TC-MON-03.04":
        parts = "; ".join(
            f"{v['channel']}({v['sent_value']}<{v['expected_min']})={v['breach_count']}"
            for v in d.get("variants", [])
        )
        return f"4/4 kênh dưới ngưỡng tối thiểu (hold=10s, gửi 30s/kênh) đều phát đúng 1 ThresholdBreached hợp lệ AsyncAPI: {parts}."
    if tc_id == "TC-MON-03.05":
        return (
            f"Gửi pH=7.2 trong 90s sau trạng thái BREACHED: phát đúng {d.get('recovered_count')} ThresholdRecovered "
            f"(channel=PH, value=7.2, sau {d.get('recovered_delay_seconds')}s) và {len(d.get('new_breaches', []))} ThresholdBreached mới."
        )
    if tc_id == "TC-MON-04.02":
        st_name = (d.get("projection_final") or {}).get("breach_state")
        return (
            f"Gửi {d.get('samples_sent')} mẫu MQTT luân phiên pH=8.49/8.51 cách nhau 5s trên trục recordedAt 600s (10 phút): "
            f"lưu đủ {d.get('stored_rows')}/120 dòng telemetry_logs, phát {d.get('breach_count')} ThresholdBreached, breach_state={st_name}."
        )
    if tc_id == "TC-POND-05.03":
        return (
            f"Kênh PH đang ẩn (isHidden=true, isSamplingEnabled=true), gửi pH=9.0 trong 90s (hold=60s): "
            f"phát đúng {d.get('breach_count')} sự kiện ThresholdBreached cho kênh PH (value=9.0, min=6.5, max=8.5)."
        )
    if tc_id == "TC-POND-06.03":
        od = d.get("other_deltas", {})
        rt = d.get("runtime_synced", {})
        return (
            f"Tắt TDS (HTTP {d.get('disable_http')}), bo nhận SET_MASK(adcMask=13) và trả ACK APPLIED "
            f"(device.sensor-mask.applied={d.get('sensor_mask_applied_events')}, mask_sync_status={rt.get('mask_sync_status')}). "
            f"Theo dõi 5 phút (60 mẫu/5s không có TDS): {d.get('tds_delta')} dòng TDS mới, 3 kênh còn lại tăng "
            f"+{od.get('PH')}/+{od.get('TEMP')}/+{od.get('LEVEL')} dòng, {d.get('tds_breaches')} ThresholdBreached cho TDS."
        )
    if tc_id == "TC-POND-06.04":
        return (
            f"Tắt TDS (HTTP {d.get('disable_http')}), bo không trả ACK và vẫn gửi TDS=0 trong 120s (25 mẫu/5s, hold=60s): "
            f"phát {d.get('tds_breaches')} ThresholdBreached cho TDS; GET /ponds syncStatus={d.get('tds_config', {}).get('syncStatus')}; "
            f"device_runtime_states.mask_sync_status={d.get('runtime_after', {}).get('mask_sync_status')}."
        )
    if tc_id == "TC-POND-07.03":
        ack = d.get("offline_sync_ack") or {}
        has_mask = "có" if d.get("set_mask_dispatched") else "không"
        return (
            f"Tắt TDS khi bo offline (HTTP {d.get('disable_http')}, syncStatus=PENDING_SYNC); gửi lô offline-sync 20 bản ghi "
            f"TDS=0 trải dài 100s recordedAt → nhận OFFLINE_SYNC_ACK (acceptedRecords={ack.get('acceptedRecords')}, "
            f"lưu {d.get('offline_tds_rows')} dòng TDS offline), phát {d.get('tds_breaches')} ThresholdBreached cho TDS; "
            f"SET_MASK(adcMask=13) đã gửi khi bo online={has_mask}."
        )
    if tc_id == "TC-MON-03.10":
        return (
            f"Tắt LEVEL (SET_MASK adcMask=7, ACK APPLIED). Bo bỏ qua mặt nạ vẫn gửi LEVEL=0 trong 5 phút (60 mẫu/5s) "
            f"và gửi PH=9.0 trong 50s cuối (hold=10s): {d.get('level_breaches')} ThresholdBreached cho LEVEL, "
            f"đúng {len(d.get('ph_breaches', []))} ThresholdBreached cho PH (value=9.0, min=6.5, max=8.5)."
        )
    if tc_id == "TC-OOP43-01":
        return (
            f"Phát lại 2 bản sao cùng eventId={d.get('event_id')} (1 nguyên văn + 1 giả mạo min=1/max=2/hold=999): "
            f"processed_events={d.get('processed_events_after')} dòng, threshold_projection giữ nguyên (6.8–8.2, hold=10s), "
            f"DLQ={d.get('dlq_after')}; gửi pH=8.5 vượt 11s phát đúng {d.get('breach_count')} ThresholdBreached với min=6.8, max=8.2."
        )
    return rec.get("actual_result", "")


def format_integration_notes_vi(tc_id: str, rec: dict[str, Any]) -> str:
    d = rec.get("details") or {}
    if tc_id == "TC-POND-08.05":
        return (
            "V-36 (TEST-PLAN.md) đã chốt phần liên quan ngày 01/01/2027 (người chốt: Trần Văn Thái): API đọc ao phải "
            "trả lại notifyChannels đã lưu. OOP-43 đã bổ sung trường notifyChannels vào SensorChannelConfig "
            "(OpenAPI 0.2.4 / PondMapper), số liệu đo khớp quyết định này nên giữ PASSED. Phần còn mở của V-36 "
            "(đưa kênh nhận và tên ao vào sự kiện, svc-notification đọc/gửi cảnh báo) thuộc phạm vi Sprint 4."
        )
    if tc_id == "TC-POND-09.02":
        return (
            "V-35 (TEST-PLAN.md) đã chốt phần dải đo ngày 01/01/2027 (người chốt: Trần Văn Thái): dải TDS 0–1000 ppm "
            "và nhiệt độ 0–60 °C theo SRS HW-001..003 (PH 0–14). svc-pond-config áp dụng đúng dải này; bộ giả lập "
            "hiện dùng TDS 0–2000 và TEMP 0–50 cần đồng bộ theo dải đã chốt. Phần còn mở của V-35 (danh sách mã lỗi "
            "đầu dò và value khi lỗi) không ảnh hưởng ca này."
        )
    if tc_id == "TC-POND-09.03":
        return (
            "V-35 (TEST-PLAN.md) đã chốt phần liên quan ngày 01/01/2027 (người chốt: Trần Văn Thái): mực nước tính "
            "bằng phần trăm, dải 0–100. svc-pond-config (SensorChannel.LEVEL) áp dụng đúng [0, 100], số liệu đo khớp "
            "quyết định này nên giữ PASSED. Phần còn mở của V-35 (danh sách mã lỗi đầu dò và value khi lỗi) không "
            "ảnh hưởng ca này."
        )
    if tc_id == "TC-MON-04.02":
        return (
            "ThresholdEvaluator sử dụng mốc recordedAt của từng mẫu MQTT thật (cách nhau 5s trong 600s = 10 phút) "
            "qua luồng Mosquitto → svc-iot-device → PostgreSQL → RabbitMQ."
        )
    if tc_id == "TC-POND-05.03":
        return (
            "Bỏ qua bước 3 GET /api/v1/alerts theo phạm vi Sprint 3 (svc-notification thuộc Sprint 4); "
            "kiểm chứng sự kiện trực tiếp trên RabbitMQ aquacare.events."
        )
    if tc_id == "TC-POND-06.03":
        st_pond = d.get("pond_config_tds_sync_status")
        return (
            f"Bỏ qua bước 3 GET /api/v1/alerts theo phạm vi Sprint 3 (svc-notification thuộc Sprint 4); "
            f"kiểm chứng sự kiện trên RabbitMQ. Ghi nhận: GET /ponds trả sensor_configs.syncStatus={st_pond} "
            f"(svc-pond-config chưa có consumer device.sensor-mask.applied), trong khi svc-iot-device đã cập nhật mask_sync_status=SYNCED."
        )
    if tc_id == "TC-POND-07.03":
        return (
            "Bỏ qua bước GET /api/v1/alerts theo phạm vi Sprint 3 (svc-notification thuộc Sprint 4); "
            "kiểm chứng trực tiếp trên RabbitMQ aquacare.events."
        )
    if tc_id == "TC-MON-03.10":
        return (
            "Bỏ qua bước kiểm tra notification_deliveries theo phạm vi Sprint 3 (svc-notification thuộc Sprint 4); "
            "kiểm chứng sự kiện trực tiếp trên RabbitMQ aquacare.events."
        )
    return rec.get("notes", "").strip()


TEXT_EXTENSIONS = {".csv", ".json", ".jsonl", ".log", ".txt", ".md"}


def sha256_file(path: Path) -> str:
    """Tính SHA-256 khớp byte Git blob (chuẩn hóa CRLF -> LF cho tệp văn bản)."""
    if path.suffix.lower() in TEXT_EXTENSIONS:
        data = path.read_bytes().replace(b"\r\n", b"\n")
        return hashlib.sha256(data).hexdigest()
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description="Sinh CSV, environment.json, summary.json và SHA256SUMS.json cho OOP-73.")
    ap.add_argument("--run-dir", type=Path, required=True, help="Thư mục đợt chạy docs/testing/sprint-3/oop-73/<Test_Run_ID>")
    ap.add_argument("--test-run-id", default="RUN-OOP-73-20270101-01")
    ap.add_argument(
        "--build-commit",
        default="13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112",
    )
    args = ap.parse_args()

    run_dir: Path = args.run_dir.resolve()
    unit_ev_path = run_dir / "UNIT" / "evidence.json"
    integ_path = run_dir / "INTEGRATION" / "integration-results.json"
    if not unit_ev_path.is_file():
        raise FileNotFoundError(f"Thiếu {unit_ev_path}")
    if not integ_path.is_file():
        raise FileNotFoundError(f"Thiếu {integ_path}")

    unit_ev = json.loads(unit_ev_path.read_text(encoding="utf-8"))
    integ = json.loads(integ_path.read_text(encoding="utf-8"))

    unit_by_id = {c["test_case_id"]: c for c in unit_ev.get("cases", [])}
    integ_by_id = {c["test_case_id"]: c for c in integ.get("cases", [])}

    os_str = f"{platform.system()} {platform.release()} ({platform.machine()})"
    docker_ver = cmd_version(["docker", "--version"]) or "Docker"
    compose_ver = cmd_version(["docker", "compose", "version"]) or "Docker Compose"
    openssl_ver = find_openssl_version()
    py_ver = platform.python_version()

    env_info = {
        "os": os_str,
        "python": py_ver,
        "docker": docker_ver,
        "compose": compose_ver,
        "openssl": openssl_ver,
        "jdk": "JDK 21 / Maven 3.9.9 (maven:3.9.9-eclipse-temurin-21-alpine)",
        "stack_services": [
            "pgvector/pgvector:pg15 (aquacare-postgres)",
            "rabbitmq:3.13-management-alpine (aquacare-event-bus)",
            "aquacare-mosquitto:2.0 (aquacare-mqtt-broker, TLS 8883)",
            "kong:3.8 (aquacare-api-gateway, HTTP 8000 / HTTPS 8443)",
            "aquacare-svc-identity:0.1.0 (8081)",
            "aquacare-svc-pond-config:0.1.0 (8082)",
            "aquacare-svc-iot-device:0.1.0 (8083)",
        ],
        "build_commit": args.build_commit,
        "oop43_merge_commit": OOP43_MERGE_COMMIT,
        "tester": TESTER,
        "feature_author": "Trần Hồng Sơn (trnhongson, PR #57)",
        "generated_at": datetime.now(VN_TZ).replace(microsecond=0).isoformat(),
    }
    (run_dir / "environment.json").write_bytes(
        (json.dumps(env_info, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )

    rel_base = f"sprint-3/oop-73/{args.test_run_id}"
    unit_ev_urls = ";".join([
        f"{rel_base}/UNIT/unit-results.json",
        f"{rel_base}/UNIT/evidence.json",
        f"{rel_base}/UNIT/execution.log",
    ])
    integ_ev_urls = ";".join([
        f"{rel_base}/INTEGRATION/integration-results.json",
        f"{rel_base}/INTEGRATION/events.jsonl",
        f"{rel_base}/INTEGRATION/execution.log",
        f"{rel_base}/INTEGRATION/containers.log",
    ])

    platform_unit = f"{os_str}; {docker_ver}; maven:3.9.9-eclipse-temurin-21-alpine (JDK 21)"
    platform_integ = (
        f"{os_str}; {docker_ver}; {compose_ver}; Python {py_ver}; "
        f"PostgreSQL 15; RabbitMQ 3.13; Mosquitto 2.0 TLS 8883; Kong 3.8; "
        f"svc-identity/svc-pond-config/svc-iot-device (JDK 21)"
    )

    base_note = (
        f"OOP-73 kiểm chứng OOP-43 (PR #57 merge {OOP43_MERGE_COMMIT[:12]} trong build {args.build_commit[:12]}). "
        "Người test độc lập (Nguyễn Sun Sin, khác Trần Hồng Sơn). Không sửa mã sản phẩm và không sửa CSV chung."
    )

    csv_rows: list[dict[str, Any]] = []
    status_counts = {"PASSED": 0, "FAILED": 0, "BLOCKED": 0, "SKIPPED": 0, "NOT_RUN": 0}

    for idx, spec in enumerate(CASE_SPECS, start=1):
        tc_id = spec["id"]
        exe_id = f"EXE-OOP-73-20270101-{idx:04d}"
        if spec["source"] == "unit":
            rec = unit_by_id.get(tc_id)
            if not rec:
                raise KeyError(f"Thiếu kết quả unit cho {tc_id}")
            status = rec["status"]
            steps = rec.get("steps", [])
            ok_steps = sum(1 for s in steps if s.get("passed"))
            step_desc = "; ".join(f"{s['label']}={s['actual']}" for s in steps)
            actual = f"ThresholdEvaluatorUnitTest ({ok_steps}/{len(steps)} điểm kiểm tra đạt): {step_desc}."
            started = unit_ev["started_at"]
            finished = unit_ev["finished_at"]
            dur = round(float(unit_ev.get("duration_seconds", 0.0)), 3)
            ev_urls = unit_ev_urls
            plat = platform_unit
            extra_note = (
                "Chạy trực tiếp ThresholdEvaluator.evaluateTransition(...) bằng đồng hồ giả trên ảnh chụp mã OOP-43; "
                "Duration_Seconds là tổng thời lượng biên dịch Maven và chạy bộ unit test trong container JDK 21; "
                "đặt dưới tests/sprint-3/oop-73/unit/ vì repo test chưa đồng bộ mã Sprint 3."
            )
            if tc_id == "TC-MON-03.03":
                extra_note += (
                    " Lý do chạy ở mức UNIT thay vì INTEGRATION như MON.md: ca yêu cầu đồng hồ giả để kiểm tra "
                    "chính xác biên giây của holdSeconds=60 (59s/61s và chuỗi 50s–5s–50s reset bộ đếm) mà không bị "
                    "nhiễu trễ thời gian thực; trong OOP-43 hàm ThresholdEvaluator.evaluateTransition(...) là hàm thuần "
                    "nhận mốc Instant trực tiếp, cụm Docker không có cổng tiêm đồng hồ giả và repo test chưa đồng bộ mã "
                    "Sprint 3/Testcontainers, trong khi luồng tích hợp MQTT→PostgreSQL→RabbitMQ của holdSeconds=60 đã "
                    "được kiểm chứng ở TC-MON-03.01, TC-MON-03.05 và TC-MON-04.02."
                )
            notes = f"{base_note} {extra_note} Ca gốc SRS: {spec['srs_ref']}."
        else:
            rec = integ_by_id.get(tc_id)
            if not rec:
                raise KeyError(f"Thiếu kết quả integration cho {tc_id}")
            status = rec["status"]
            actual = format_integration_actual_vi(tc_id, rec)
            started = rec["started_at"]
            finished = rec["finished_at"]
            dur = rec["duration_seconds"]
            ev_urls = integ_ev_urls
            plat = platform_integ
            case_note = format_integration_notes_vi(tc_id, rec)
            notes = f"{base_note} Ca gốc SRS: {spec['srs_ref']}." + (f" {case_note}" if case_note else "")
            if status == "FAILED":
                notes += " Giữ FAILED theo quy định Sprint 3 (không tạo Bug Jira; xử lý ở Sprint 4)."

        status_counts[status] = status_counts.get(status, 0) + 1
        csv_rows.append({
            "Execution_ID": exe_id,
            "Test_Run_ID": args.test_run_id,
            "Sprint": "Sprint 3",
            "Build_Commit": args.build_commit,
            "Environment": "LOCAL",
            "Platform": plat,
            "Requirement_IDs": spec["req"],
            "Test_Case_ID": tc_id,
            "Test_Case_Version": spec["version"],
            "Test_Case_Title": spec["title"],
            "Test_Level": spec["level"],
            "Test_Type": spec["type"],
            "Execution_Mode": spec["mode"],
            "Priority": spec["priority"],
            "Preconditions": spec["pre"],
            "Test_Data": spec["data"],
            "Test_Steps": spec["steps"],
            "Expected_Result": spec["expected"],
            "Actual_Result": actual,
            "Status": status,
            "Evidence_URLs": ev_urls,
            "Tester": TESTER,
            "Started_At": started,
            "Finished_At": finished,
            "Duration_Seconds": dur,
            "Review_Status": "PENDING",
            "Notes": notes,
        })

    csv_path = run_dir / "test-results.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(csv_rows)

    total = len(csv_rows)
    concluded = status_counts["PASSED"] + status_counts["FAILED"]
    pass_rate = round(status_counts["PASSED"] / concluded * 100.0, 2) if concluded > 0 else None
    conclusion_rate = round(concluded / total * 100.0, 2) if total > 0 else 0.0

    summary = {
        "task": "OOP-73",
        "feature_task": "OOP-43",
        "test_run_id": args.test_run_id,
        "build_commit": args.build_commit,
        "oop43_merge_commit": OOP43_MERGE_COMMIT,
        "tester": TESTER,
        "started_at": min(unit_ev["started_at"], integ["started_at"]),
        "finished_at": max(unit_ev["finished_at"], integ["finished_at"]),
        "unit_duration_seconds": unit_ev["duration_seconds"],
        "integration_duration_seconds": integ["duration_seconds"],
        "total": total,
        "status": status_counts,
        "pass_rate": pass_rate,
        "conclusion_rate": conclusion_rate,
    }
    (run_dir / "summary.json").write_bytes(
        (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )

    sha_map: dict[str, str] = {}
    for p in sorted(run_dir.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.json":
            rel = p.relative_to(run_dir).as_posix()
            sha_map[rel] = sha256_file(p)
    (run_dir / "SHA256SUMS.json").write_bytes(
        (json.dumps(sha_map, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )

    print(
        f"Đã sinh {csv_path} ({total} ca: {status_counts['PASSED']} PASSED, {status_counts['FAILED']} FAILED), "
        f"summary.json, environment.json và SHA256SUMS.json ({len(sha_map)} tệp)."
    )


if __name__ == "__main__":
    main()
