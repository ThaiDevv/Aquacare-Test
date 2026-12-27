# svc-iot-device (OOP-7, OOP-29)

Cửa ngõ duy nhất giữa hệ thống và bo mạch IoT (`iot_device_schema`).

```
svc-pond-config ──RabbitMQ (pond.mac.bound / unbound)──> svc-iot-device ──> iot_device_schema.device_runtime_states
bo mạch / giả lập ──MQTT (telemetry QoS1, heartbeat QoS0)──> Mosquitto ──> svc-iot-device
                                                                               ├──> iot_device_schema.telemetry_logs
                                                                               ├──> iot_device_schema.outbox_events ──> RabbitMQ (device.offline)
                                                                               ├──> RabbitMQ (device.telemetry.ingested)
                                                                               └──> WebSocket /ws/v1/ponds/{pondId}/live (telemetry & device_status)
```

## Chức năng chính

1. **Ánh xạ MAC sang ao động (OOP-29 / S2-07):**
   - Tiêu thụ sự kiện `pond.mac.bound` (`MacBound`) và `pond.mac.unbound` (`MacUnbound`) từ exchange `aquacare.events` qua các queue durable `svc-iot-device.pond.mac.bound` và `svc-iot-device.pond.mac.unbound` (kèm DLQ `svc-iot-device.pond.mac.bound.dlq`, `svc-iot-device.pond.mac.unbound.dlq`).
   - Không gọi trực tiếp CSDL của `svc-pond-config`; lưu bản sao trạng thái tại `iot_device_schema.device_runtime_states` và chống trùng lặp lũy đẳng theo `eventId` trên `iot_device_schema.processed_events`.
   - Đổi ao của một MAC có hiệu lực ngay với số đo mới mà không cần khởi động lại service; MAC chưa gắn ao sẽ bỏ qua telemetry và không tạo dòng `telemetry_logs`.
   - Khi `MacUnbound` mới hơn tới trước `MacBound` cũ hơn (do 2 queue chạy song song), dịch vụ ghi nhận mốc `binding_updated_at` kèm `logical_pond_id = NULL` để chặn `MacBound` cũ gắn lại MAC vào ao đã gỡ.
2. **Thu nhận Telemetry (OOP-7):**
   - Subscribe `aquacare/nodes/+/telemetry` (QoS 1), kiểm tra payload `MqttTelemetry`.
   - Lưu từng kênh `PH`, `TDS`, `TEMP`, `LEVEL` vào `telemetry_logs` với khóa lũy đẳng `{mac}:{seq}:{channel_code}`, đẩy WebSocket `type: "telemetry"` và phát `TelemetryIngested`.
3. **Giám sát Heartbeat & Phát hiện Offline trong 90 giây (FR-DEV-002, NFR-REL-003):**
   - Subscribe `aquacare/nodes/+/heartbeat` (QoS 0), kiểm tra payload `MqttHeartbeat` (`uptimeSec`, `fwVersion`, `rssi`).
   - Lưu `last_heartbeat_at`, `current_fw_version`, `last_uptime_sec`, `last_rssi` và chuyển `is_online = true`.
   - Chặn các gói heartbeat đến trễ/trùng lặp/đảo thứ tự (cũ hơn `last_heartbeat_at` hoặc `uptimeSec <= last_uptime_sec` không khớp kịch bản khởi động lại) để tránh nhấp nháy trạng thái hoặc gia hạn `last_heartbeat_at` ngoài ý muốn.
   - Bộ quét định kỳ chuyển các thiết bị có `last_heartbeat_at` quá 90 giây sang `Offline` một cách nguyên tử, ghi đúng **một** sự kiện `DeviceOffline` (`device.offline`) vào `iot_device_schema.outbox_events` trong cùng giao dịch rồi relay lên RabbitMQ (bật Publisher Confirms + FIFO theo `aggregate_id`), đồng thời đẩy `device_status` lên WebSocket. Khi có heartbeat mới trở lại, thiết bị chuyển lại `Online`.
4. **Cung cấp trạng thái kết nối cho Web (FR-MON-001):**
   - **WebSocket `/ws/v1/ponds/{pondId}/live`:** ngay sau bản tin `auth` hợp lệ, gửi ảnh chụp `type: "device_status"` (`ONLINE` / `OFFLINE` / `UNBOUND`), và tiếp tục đẩy mỗi khi nhận heartbeat, phát hiện Offline hoặc đổi liên kết MAC.

## Chạy trên máy cá nhân

Dùng JDK 21. Chép `.env.example` trong thư mục dịch vụ thành `.env`, điền thông tin kết nối PostgreSQL, RabbitMQ và MQTT.
Dịch vụ yêu cầu `DB_PASSWORD` (hoặc `DB_PASSWORD_IOT_DEVICE`) và `MQTT_PASSWORD` có giá trị.
Flyway quản lý migration `V1__create_telemetry_logs.sql` và `V2__create_device_runtime_states.sql`.

Từ thư mục gốc của repo, chạy:

```sh
mvn -f services/pom.xml -pl svc-iot-device -am verify
java -jar services/svc-iot-device/target/svc-iot-device.jar
```

Kiểm tra `http://localhost:8083/health/ready`.

| Biến môi trường | Mặc định |
|---|---|
| `DB_URL`, `DB_USER`, `DB_PASSWORD` | Ghép từ `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_SSLMODE`; dự phòng `DB_USERNAME`, `DB_PASSWORD_IOT_DEVICE` |
| `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_USERNAME`, `RABBITMQ_PASSWORD`, `RABBITMQ_VHOST` | `localhost`, `5672`, `guest`, `guest`, `/` |
| `MQTT_URL`, `MQTT_USERNAME`, `MQTT_PASSWORD`, `MQTT_CLIENT_ID` | `tcp://localhost:1883`, `svc-iot-device`, bắt buộc, `svc-iot-device` |
| `WS_ALLOWED_ORIGIN_PATTERNS` | `http://localhost:5173,http://127.0.0.1:5173` |
| `HEARTBEAT_OFFLINE_TIMEOUT_SECONDS` | `90` (phải `> 0`) |
| `HEARTBEAT_OFFLINE_CHECK_INTERVAL_MS` | `5000` (phải `> 0`) |
| `HEARTBEAT_REBOOT_TOLERANCE_SECONDS` | `5` (phải `>= 0`) |
| `HEARTBEAT_DETECTOR_ENABLED` | `true` |
| `OUTBOX_EXCHANGE`, `OUTBOX_POLL_DELAY_MS`, `OUTBOX_BATCH_SIZE`, `OUTBOX_MAX_RETRIES`, `OUTBOX_BASE_RETRY_DELAY_SECONDS`, `OUTBOX_MAX_RETRY_DELAY_SECONDS`, `OUTBOX_PUBLISH_CONFIRM_TIMEOUT_MS`, `OUTBOX_RELAY_ENABLED` | `aquacare.events`, `500`, `50`, `50`, `2`, `60`, `5000`, `true` |
| `SERVER_PORT` | `8083` |

## Định dạng bản tin WebSocket `/ws/v1/ponds/{pondId}/live`

Sau khi client gửi `{"type":"auth","token":"<JWT>"}`:

- Bản tin số đo (`type: "telemetry"`): giữ nguyên định dạng OOP-7 (`deviceMac` 12 ký tự hex viết hoa để tương thích OOP-9).
- Bản tin trạng thái kết nối (`type: "device_status"`):

```json
{
  "type": "device_status",
  "pondId": "11111111-1111-4111-8111-111111111111",
  "deviceMac": "A1:B2:C3:D4:E5:F6",
  "status": "ONLINE",
  "online": true,
  "lastHeartbeatAt": "2026-12-22T01:30:00Z",
  "fwVersion": "sim-0.1.0",
  "rssi": -58,
  "uptimeSec": 120,
  "statusChangedAt": "2026-12-22T01:28:00Z",
  "updatedAt": "2026-12-22T01:30:00Z"
}
```

Khi ao chưa gắn thiết bị, `status` là `"UNBOUND"`, `online` là `false` và `deviceMac` là `null`.

| Trường hợp | Server xử lý |
|---|---|
| `pondId` không phải UUID | Đóng với mã `1007` |
| Không gửi `auth` trong 10 giây, bản tin đầu không phải `auth`, `token` thiếu/hết hạn/sai chữ ký RS256/sai `iss`, sai vai trò (`CUSTOMER`) hoặc không phải chủ ao | Đóng với mã `1008` |
| Header `Origin` không nằm trong `WS_ALLOWED_ORIGIN_PATTERNS` | Từ chối bắt tay, HTTP `403` |

## Sự kiện `DeviceOffline`

Phát qua Transactional Outbox lên exchange `aquacare.events`, routing key `device.offline`, theo `contracts/asyncapi.yaml`:

```json
{
  "eventId": "c1f80e34-6b7b-4f7c-8e8b-0f64cc9672f2",
  "eventType": "DeviceOffline",
  "occurredAt": "2026-12-22T01:31:35Z",
  "correlationId": "c1f80e34-6b7b-4f7c-8e8b-0f64cc9672f2",
  "deviceMac": "A1:B2:C3:D4:E5:F6",
  "pondId": "11111111-1111-4111-8111-111111111111",
  "lastHeartbeatAt": "2026-12-22T01:30:00Z"
}
```

Nếu bo mạch chưa gắn ao khi mất kết nối, trường `pondId` được bỏ qua để khớp lược đồ `DeviceOffline`.

## Giới hạn hiện tại

- WebSocket `/ws/v1/ponds/{pondId}/live` đã kiểm tra chữ ký RS256 JWT, `exp`, `iss`, vai trò `CUSTOMER` và quyền sở hữu ao qua `svc-pond-config` (OOP-27).
- Không mở endpoint REST ngoài hợp đồng `contracts/openapi.yaml` (chỉ cung cấp trạng thái qua WebSocket `device_status` cho tới khi có hợp đồng OpenAPI tương ứng).
- Sự kiện `DeviceOffline` đã đi qua Transactional Outbox (`iot_device_schema.outbox_events`); sự kiện `TelemetryIngested` vẫn phát trực tiếp trên luồng bất đồng bộ của OOP-7.
- Định dạng bản tin WebSocket ở trên chưa có trong `contracts/`. Web (OOP-9) cần dùng đúng định dạng này.
