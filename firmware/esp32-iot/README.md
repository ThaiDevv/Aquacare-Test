# AquaCare ESP32-S3 IoT Firmware (`firmware/esp32-iot`)

Firmware ESP32-S3-N16R8 cho nút IoT AquaCare, bám sát:
- [`contracts/asyncapi.yaml`](../../contracts/asyncapi.yaml) (MQTT topics, payload `MqttTelemetry`, `MqttHeartbeat`, `MqttOfflineBatch`, `MqttAck` và các lệnh `SET_MASK`, `RELAY`, `FEEDER`, `SET_SAFETY_PARAMS`, `OTA`).
- [`hardware/pinout.md`](../../hardware/pinout.md) (OOP-10 bản 0.4).
- [`tools/node-simulator/simulator.py`](../../tools/node-simulator/simulator.py) (mô hình dữ liệu mẫu cho chế độ test `sim`).

## 1. Sơ đồ chân trên ESP32-S3-N16R8

| Chân | Chức năng | Ghi chú |
|---|---|---|
| `GPIO18` (`J22.11`) | `UART_ESP_RX` (UART1 RX, 115200 8N1) | Nối `PA9` (`UART_STM_TX`) của STM32 qua điện trở `R16` 1 kΩ |
| `GPIO17` (`J22.10`) | `UART_ESP_TX` (UART1 TX, 115200 8N1) | Nối `PA10` (`UART_STM_RX`) của STM32 qua điện trở `R17` 1 kΩ |
| `GPIO0` | Nút `BOOT` (mức thấp) | Giữ lúc khởi động hoặc giữ ≥ 3 giây để bật SoftAP Captive Portal |
| `GPIO48` | LED RGB tích hợp | Xanh dương nhấp nháy = SoftAP (chưa đặt WiFi); Vàng nhấp nháy = đang kết nối; Xanh lá = online (`uart`); Xanh ngọc = online (`sim`); Đỏ nhấp nháy = broker từ chối tài khoản (vẫn tự thử lại mỗi 30 giây) |

Không đụng các chân cấm trên bản N16R8: `GPIO33–37` (Flash/PSRAM), `GPIO19–20` (USB CDC/JTAG), `GPIO43–44` (UART0), `GPIO3/45/46`.

Giao thức khung UART1 giữa ESP32 và STM32:
- Chiều TX (`ESP32 -> STM32`): `<json>*<4HEX_CRC16>\n` dùng `CRC-16/CCITT-FALSE` (`poly=0x1021`, `init=0xFFFF`).
- Chiều RX (`STM32 -> ESP32`): nhận `<json>*<4HEX_CRC16>\n` (xác minh CRC-16) hoặc `<json>\n` thuần để tiện bring-up.

## 2. Hợp đồng MQTT

MAC MQTT dùng 12 ký tự hex viết hoa không dấu `:` (ví dụ `441BF6FDCA24`), còn giao diện Web/API dùng dạng có dấu `:` (`44:1B:F6:FD:CA:24`).

| Topic | Chiều | QoS | Mô tả |
|---|---|---|---|
| `aquacare/nodes/{MAC}/telemetry` | Publish | 1 | `{"seq":...,"recordedAt":"...Z","readings":{"PH":...,"TDS":...,"TEMP":...,"LEVEL":...}}` |
| `aquacare/nodes/{MAC}/heartbeat` | Publish | 0 | `{"uptimeSec":...,"fwVersion":"esp32-0.1.0","rssi":...}` (mỗi 15–30s, mặc định 20s) |
| `aquacare/nodes/{MAC}/offline-sync` | Publish | 1 | Đẩy lô FIFO từ bộ đệm vòng PSRAM (512 bản ghi, 5 bản ghi/lô) khi có mạng lại |
| `aquacare/nodes/{MAC}/commands` | Subscribe | 1 | Nhận `SET_MASK`, `RELAY`, `FEEDER`, `SET_SAFETY_PARAMS`, `OTA` (chống lặp 32 `commandId` gần nhất; chế độ `uart` chuyển tiếp xuống STM32 với timeout ACK 2,5s) |
| `aquacare/nodes/{MAC}/ack` | Publish | 1 | Trả `APPLIED`, `REJECTED_LOCAL`, `DUPLICATE`, `TIMEOUT` theo `commandId` |

## 3. Cấu hình động (lưu NVS, không hardcode mật khẩu)

### Kênh 1: Giao diện Web AquaCare (IP LAN & SoftAP Captive Portal)
- Giao diện cấu hình nhúng 100% offline đồng bộ hệ thống thiết kế AquaCare (`portal_web.cpp`), phục vụ đồng thời trên cả hai đường truy cập:
  - **Qua mạng LAN (`http://<IP>/`)**: tự động sẵn sàng ngay khi ESP32-S3 kết nối WiFi STA (xem IP trên Serial log hoặc router), hoạt động bình thường kể cả khi SoftAP đang tắt. Phải đăng nhập: tên `admin`, mật khẩu trang cài đặt của bo.
  - **Qua SoftAP Captive Portal (`http://192.168.4.1/`)**: tự động phát mạng WiFi WPA2 `AquaCare-Setup-<4 ký tự cuối MAC>` (ví dụ `AquaCare-Setup-CA24`) khi chưa có WiFi SSID trong NVS, khi WiFi STA mất kết nối quá 30 giây (cơ chế fallback tránh bị khóa ngoài), khi giữ nút `GPIO0` (`BOOT`) lúc khởi động hoặc giữ ≥ 3 giây, hoặc khi chạy `ap on` qua Serial CLI. Khi đã có WiFi và 3 phút không ai dùng trang cài đặt, SoftAP tự đóng.
  - **Mật khẩu trang cài đặt**: 10 ký tự ngẫu nhiên, mỗi bo một mật khẩu, sinh một lần ở lần chạy đầu và giữ nguyên khi reset cấu hình. Xem trên Serial khi SoftAP bật hoặc bằng lệnh `status`. Dùng chung cho WiFi SoftAP và đăng nhập qua LAN.
- Các tham số và tính năng trên giao diện web:
  - Cấu hình WiFi SSID/Password (để trống mật khẩu để giữ nguyên giá trị đã lưu; có ô chọn xóa mật khẩu cho mạng mở), MQTT Host (mặc định `192.168.58.26`), Port (`8883` TLS / `1883` non-TLS), Username (để trống = MAC của bo, ví dụ `441BF6FDCA24`; không dùng tài khoản của service vì ACL sẽ chặn), Password, chế độ TLS (`ca` mặc định, kiểm chứng chỉ của broker; `insecure` chỉ để chẩn đoán; `off` cho cổng 1883), chu kỳ Telemetry (`1–3600s`) và Heartbeat (`15–30s`).
  - **Chọn chế độ dữ liệu (`uart` / `sim`) với nút chọn nhanh**: ngoài ô `<select name="data_mode">`, giao diện có sẵn hai nút chọn nhanh `uart · STM32` và `sim · Test E2E` đồng bộ trực tiếp với form để thao tác tin cậy trên cửa sổ Captive Portal của iOS/di động (form vẫn hoạt động đầy đủ kể cả khi tắt JavaScript).
  - Ghi NVS bền vững có cơ chế ghi lại và kiểm chứng đọc lại (`config_store.cpp`), kèm trì hoãn tái cấu hình mạng/khởi động lại `350 ms` để phản hồi HTTP `POST /save`, `POST /reboot`, `POST /reset` trả về trọn vẹn không bị cắt kết nối.
  - Cung cấp endpoint chẩn đoán JSON `GET /api/status` (header `Cache-Control: no-store`, không trả mật khẩu WiFi/MQTT).

### Kênh 2: Serial CLI (UART0/CH343 hoặc USB CDC, 115200 baud)
```text
help
status
set wifi "<SSID>" "<PASSWORD>"
set mqtt 192.168.58.26 8883 441BF6FDCA24 "<MQTT_PASSWORD>"
set tls ca
set mode sim
set interval 5 20
ap on
ap off
sim-once
uart-tx {"cmd":"RELAY","commandId":"test-1","relay":"PUMP","on":true}
reset-cfg
reboot
```

### Chuẩn bị broker cho bo thật
1. Trong `.env`: `MQTT_NODE_ACCOUNTS=<MAC>:<mật_khẩu>` và `MQTT_TLS_EXTRA_SAN=IP:<IP máy chạy broker>`, rồi chạy `docker compose up -d --build mqtt-broker`.
2. Lấy CA để dán vào ô **CA Certificate PEM** trên trang cài đặt: `docker compose exec mqtt-broker cat /mosquitto/certs/ca.crt`. Với `ca` mà chưa có PEM, bo không kết nối MQTT và không tự hạ xuống `insecure`.

Bo chỉ gửi số đo sau khi có giờ NTP, để `recordedAt` luôn đúng. Heartbeat không cần giờ nên vẫn gửi ngay khi nối được broker.

## 4. Build và nạp bằng Arduino CLI

Cài thư viện phụ thuộc (chỉ cần chạy một lần):
```powershell
arduino-cli lib install "ArduinoJson" "MQTT"
```

> **Lưu ý quan trọng trên Windows:** Nếu thư mục `Documents` của người dùng nằm trong đường dẫn chứa dấu tiếng Việt hoặc khoảng trắng/OneDrive (ví dụ `OneDrive\Tài liệu\Arduino\libraries`), trình biên dịch GCC của ESP32 có thể báo lỗi tìm header. Hãy đặt/cài thư viện vào một thư mục thuần ASCII như `%LOCALAPPDATA%\Arduino15\libraries` và luôn truyền `--libraries $LIBS` khi chạy `arduino-cli compile`.

### Cách 1: Cổng USB-C UART0 qua chip CH343 (cổng bên phải, ví dụ `COM5` — `CDCOnBoot=default`)
Dùng `CDCOnBoot=default` để log boot và Serial CLI đi qua cổng UART0 của chip CH343:
```powershell
$FQBN = "esp32:esp32:esp32s3:FlashSize=16M,FlashMode=qio,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi,CDCOnBoot=default,USBMode=hwcdc"
$LIBS = "$env:LOCALAPPDATA\Arduino15\libraries"
arduino-cli compile --fqbn $FQBN --libraries $LIBS firmware/esp32-iot
arduino-cli upload -p COM5 --fqbn $FQBN firmware/esp32-iot
```

### Cách 2: Cổng USB Native OTG (cổng bên trái, ví dụ `COM9` — `CDCOnBoot=cdc`)
Dùng `CDCOnBoot=cdc` để log boot và Serial CLI đi qua cổng USB CDC tích hợp của ESP32-S3:
```powershell
$FQBN = "esp32:esp32:esp32s3:FlashSize=16M,FlashMode=qio,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi,CDCOnBoot=cdc,USBMode=hwcdc"
$LIBS = "$env:LOCALAPPDATA\Arduino15\libraries"
arduino-cli compile --fqbn $FQBN --libraries $LIBS firmware/esp32-iot
arduino-cli upload -p COM9 --fqbn $FQBN firmware/esp32-iot
```
