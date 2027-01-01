# OOP-68 — Bộ kiểm thử ESP32: WiFi, MQTTS và Heartbeat (OOP-33)

Thư mục này chứa đặc tả ca kiểm thử bổ sung, bộ kiểm thử tự động không cần phần cứng và công cụ hỗ trợ kiểm chứng trên bo ESP32-S3 thật cho task **OOP-68** (kiểm chứng tính năng **OOP-33** — `[S2-11] ESP32 kết nối WiFi, MQTTS và gửi heartbeat`).

- **Yêu cầu SRS liên quan:** `FR-DEV-002`, `FR-MON-001`, `NFR-SEC-001`, `SW-ENV-004`, `COM-001`, `COM-002`, `CON-MICRO-003`, `NFR-REL-003`.
- **Quyết định chốt V-14 (27/12/2026):** giữ mốc 90 giây, chấp nhận báo Offline chậm tối đa 5 giây (tức **≤ 95 giây**). Trạng thái Online/Offline chỉ dựa vào heartbeat.
- **Ngoài phạm vi:** UART với STM32 (OOP-39), nhận lệnh, lưu đệm khi mất mạng, OTA, trang cài WiFi dành cho khách (OOP-53).

## Cấu trúc tệp

| Đường dẫn | Mục đích |
|---|---|
| `tests/sprint-3/oop-68/test-cases.md` | Đặc tả đầy đủ 7 ca của OOP-68 (`TC-INFRA-06.01`, `TC-DEV-04.02`, `TC-OOP33-01`..`05`), ca tích hợp broker `TC-OOP33-BROKER-01` và 10 mục unit test firmware `UT-FW-01`..`10`. |
| `tests/sprint-3/oop-68/run_infra06_and_broker_oop33.py` | Tự động dựng Mosquitto từ `infra/mosquitto/`, chạy `TC-INFRA-06.01` (4 biến thể A/B/C/D) và `TC-OOP33-BROKER-01` (tài khoản theo MAC, ACL, SAN, tiêu cực TLS/Auth, contract AsyncAPI). |
| `tests/sprint-3/oop-68/hardware_verifier.py` | Công cụ hỗ trợ thu log & kiểm chứng tự động khi có bo ESP32-S3 thật (`heartbeat-watch`, `wifi-flap`, `offline-watch`, `check-portal`). |
| `tests/sprint-3/oop-68/generate_artifacts.py` | Tổng hợp kết quả thực thi JSON thành `test-results.csv` (UTF-8 BOM, CRLF) và `SHA256SUMS.json`. |
| `tests/sprint-3/oop-68/build_report.py` | Sinh báo cáo Word đơn sắc `docs/testing/sprint-3/oop-68/REPORT.docx` từ mẫu `docs/testing/templates/TEST-REPORT-TEMPLATE.docx`. |
| `firmware/esp32-iot/tests/` | Bộ unit test C++ biên dịch và chạy trực tiếp mã nguồn `firmware/esp32-iot/` trên máy tính (theo `README-TEST.md`). |

## Cách chạy phần không cần bo thật

### 1. Chạy `TC-INFRA-06.01` và kiểm chứng broker Mosquitto OOP-33 (`TC-OOP33-BROKER-01`)

Yêu cầu: Docker Desktop/Engine đang chạy, Python 3.11+ đã cài `paho-mqtt` và `pyyaml`.

```powershell
python tests/sprint-3/oop-68/run_infra06_and_broker_oop33.py `
  --out-dir docs/testing/sprint-3/oop-68/RUN-OOP-68-20270101-01
```

Script tự tạo mật khẩu ngẫu nhiên tạm thời trong RAM, tự lọc/che mọi bí mật (`***REDACTED***`) trước khi ghi log, và tự dọn container/network tạm trong khối `finally`.

### 2. Chạy unit test firmware C++ trên máy tính (`UT-FW-01`..`10`)

Xem chi tiết tại [firmware/esp32-iot/tests/README.md](../../../firmware/esp32-iot/tests/README.md). Chạy bằng Docker (không cần cài compiler trên Windows):

```powershell
python firmware/esp32-iot/tests/run_host_tests.py `
  --out-dir docs/testing/sprint-3/oop-68/RUN-OOP-68-20270101-01/UT-FW
```

## Cách chạy phần có bo ESP32-S3 thật (khi đủ thiết bị)

> **Cảnh báo an toàn điện:** Chỉ cấp nguồn bằng USB hoặc adapter 1, tháo adapter 2. Không nối bơm, sục khí, máy cho ăn. Không đưa mật khẩu WiFi/MQTT hay chứng chỉ riêng (`ca.key`, `server.key`) vào git, log hoặc ảnh chụp.

1. Chuẩn bị broker Mosquitto cổng 8883 có TLS với `MQTT_NODE_ACCOUNTS=<MAC>:<pass>` và `MQTT_TLS_EXTRA_SAN=IP:<IP_LAN>` (hoặc tên miền VPS).
2. Lấy file `ca.crt` tạm ở ngoài repo, cấu hình bo qua Serial CLI hoặc Web Portal (`http://192.168.4.1/` hoặc `http://<IP>/`).
3. Chạy các lệnh kiểm chứng tự động (truyền mật khẩu qua biến môi trường, không gõ trực tiếp vào log):
   ```powershell
   # TC-OOP33-02: Theo dõi heartbeat 10 phút (600 giây) và kiểm hợp đồng contracts/asyncapi.yaml
   # Mặc định yêu cầu tối thiểu 19 bản tin trong 600s (floor(duration / max-interval) - 1), QoS=0, retain=false,
   # delta nằm trong [15, 30]s và không có khoảng im lặng đầu/cuối vượt 32s (có thể tùy chỉnh bằng --min-messages)
   $env:OOP68_MQTT_PASS = "<mật-khẩu-service-monitor>"
   python tests/sprint-3/oop-68/hardware_verifier.py heartbeat-watch `
     --host <BROKER_HOST> --port 8883 --cafile <PATH_TO_CA_CRT> `
     --user <SERVICE_USER> --mac <12_HEX_MAC> --duration 600 `
     --expected-fw-version esp32-0.1.0 `
     --out docs/testing/sprint-3/oop-68/<RUN_ID>/TC-OOP33-02

   # TC-OOP33-04: Theo dõi 5 lần tắt/bật điểm phát WiFi riêng
   python tests/sprint-3/oop-68/hardware_verifier.py wifi-flap `
     --host <BROKER_HOST> --port 8883 --cafile <PATH_TO_CA_CRT> `
     --user <SERVICE_USER> --mac <12_HEX_MAC> --cycles 5 `
     --out docs/testing/sprint-3/oop-68/<RUN_ID>/TC-OOP33-04

   # TC-DEV-04.02: Rút nguồn USB/adapter 1 đủ 3 lần, đo thời gian chuyển Offline <= 95s (V-14) qua WebSocket live
   $env:OOP68_JWT_TOKEN = "<JWT-chủ-ao>"
   python tests/sprint-3/oop-68/hardware_verifier.py offline-watch `
     --ws-url wss://<KONG_HOST>/ws/v1/ponds/<POND_ID>/live `
     --host <BROKER_HOST> --port 8883 --cafile <PATH_TO_CA_CRT> `
     --user <SERVICE_USER> --mac <12_HEX_MAC> --cycles 3 --max-offline-sec 95 `
     --out docs/testing/sprint-3/oop-68/<RUN_ID>/TC-DEV-04.02

   # TC-OOP33-05: Kiểm tra /api/status xác nhận đổi WiFi không nạp lại firmware và không lộ mật khẩu
   $env:OOP68_PORTAL_PASS = "<mật-khẩu-portal-của-bo>"
   python tests/sprint-3/oop-68/hardware_verifier.py check-portal `
     --url http://<ESP32_IP>/api/status --expected-ssid "<WIFI_B_SSID>" `
     --out docs/testing/sprint-3/oop-68/<RUN_ID>/TC-OOP33-05
   ```
4. Với `TC-DEV-04.02`: nếu chạy không dùng `--ws-url`, lệnh `offline-watch` tự chuyển sang chế độ bấm giờ thủ công kết hợp theo dõi Web (và đối chiếu MQTT nếu có `--host`), xác nhận cả 3/3 lần báo `Offline` ≤ 95 giây (V-14) và lưu kèm video + `offline_watch.json`.
