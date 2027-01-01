# Unit Test Firmware ESP32-S3 trên máy tính (`firmware/esp32-iot/tests/`)

Bộ unit test C++17 biên dịch và thực thi **trực tiếp mã nguồn sản phẩm** trong `firmware/esp32-iot/` (`protocol_contract.h`, `config_store.cpp`, `uart_bridge.cpp`, `serial_cli.cpp`, `portal_web.cpp`, `esp32-iot.ino`) trên máy tính bằng đồng hồ giả và mock tối thiểu (không sửa mã sản phẩm, không gọi mạng thật, không dùng `sleep`).

## Danh mục 10 mục kiểm thử (`UT-FW-01` .. `UT-FW-10`)

| Mã | Nhóm | Đối tượng kiểm | Nguồn đối chiếu |
|---|---|---|---|
| `UT-FW-01` | `UT-FW-CORE` | `protocol_contract.h` (hằng số, topic MQTT, `parseTlsMode`, `parseDataMode`, `crc16Ccitt`, `isValidSafetyMintermMask`) | `contracts/asyncapi.yaml`, `FR-DEV-004` |
| `UT-FW-02` | `UT-FW-CORE` | `config_store.cpp` (mặc định `tlsMode=ca`, port 8883, clamp biên heartbeat `15..30s`, `portal_pass` bền vững qua `reset()`) | OOP-33 (`de6df9e`), `NFR-SEC-001` |
| `UT-FW-03` | `UT-FW-CORE` | `serial_cli.cpp` (đổi WiFi/MQTT không nạp lại firmware, từ chối biên `hb < 15` / `hb > 30`, che mật khẩu thành `***`) | `TC-OOP33-05`, `NFR-SEC-001` |
| `UT-FW-04` | `UT-FW-CORE` | `portal_web.cpp` (Digest Auth trên LAN, `Cache-Control: no-store`, `/api/status` không rò mật khẩu, `POST /save` đổi WiFi, escape XSS) | OOP-33 (`de6df9e`), `TC-OOP33-05` |
| `UT-FW-05` | `UT-FW-CORE` | `esp32-iot.ino` bảo mật TLS/Auth: thiếu CA ở `tls=ca` không kết nối & không hạ `insecure`; user mặc định là MAC 12-hex; backoff auth 30s & TLS 2→4→8→16→30s | `TC-OOP33-03`, `NFR-SEC-001` |
| `UT-FW-06` | `UT-FW-CORE` | `esp32-iot.ino` chu kỳ heartbeat 10 phút (`600s`) với `hb_sec=20`, đối chiếu schema `MqttHeartbeat`, QoS 0, đơn điệu `uptimeSec` | `TC-OOP33-02`, `contracts/asyncapi.yaml` |
| `UT-FW-07` | `UT-FW-HB-EDGE` | `esp32-iot.ino` giá trị biên `hb_sec=15s` khi TLS handshake kéo dài 3s — kiểm tra khoảng cách giữa HB #1 và HB #2 theo ngưỡng `15..30s` | `contracts/asyncapi.yaml`, `TC-OOP33-02` |
| `UT-FW-08` | `UT-FW-CORE` | `uart_bridge.cpp` xác minh khung CRC-16 đúng/sai, chống tràn dòng > 2048 byte | `HW-006`, `firmware/esp32-iot/README.md` |
| `UT-FW-09` | `UT-FW-CORE` | `esp32-iot.ino` `pollWifi()`: reconnect sau 15s, SoftAP fallback sau 30s, tự đóng SoftAP sau 180s không dùng | `TC-OOP33-04`, OOP-33 (`de6df9e`) |
| `UT-FW-10` | `UT-FW-CORE` | `esp32-iot.ino` NTP guard: chưa có giờ NTP không gửi telemetry giả 1970 nhưng vẫn gửi heartbeat; có NTP gửi `recordedAt` ISO 8601 UTC | OOP-33 (`de6df9e`), `FR-MON-001` |

## Cách chạy

### Cách 1: Tự động qua Python runner (hỗ trợ cả `g++` cục bộ lẫn Docker `alpine:3.20`)

```powershell
python firmware/esp32-iot/tests/run_host_tests.py `
  --out-dir docs/testing/sprint-3/oop-68/RUN-OOP-68-20270101-01/UT-FW
```

### Cách 2: Biên dịch trực tiếp bằng `g++` trên Linux / macOS / WSL

```bash
g++ -std=c++17 -Wall -Wextra -Wno-unused-function \
  -Ifirmware/esp32-iot/tests/mocks -Ifirmware/esp32-iot \
  firmware/esp32-iot/config_store.cpp \
  firmware/esp32-iot/uart_bridge.cpp \
  firmware/esp32-iot/serial_cli.cpp \
  firmware/esp32-iot/portal_web.cpp \
  firmware/esp32-iot/tests/test_esp32_oop33.cpp \
  -o /tmp/test_esp32_oop33
/tmp/test_esp32_oop33
```
