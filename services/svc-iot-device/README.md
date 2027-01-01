# svc-iot-device (OOP-7, OOP-29, OOP-38, OOP-41, OOP-42, OOP-43)

Cửa ngõ duy nhất giữa hệ thống và bo mạch IoT (`iot_device_schema`).

```
svc-pond-config ──RabbitMQ (pond.mac.bound / unbound)────────────> svc-iot-device ──> iot_device_schema.device_runtime_states, device_commands & pending_mask_events
svc-pond-config ──RabbitMQ (pond.threshold.updated / sensor-mask)> svc-iot-device ──> iot_device_schema.threshold_projection & SET_MASK
bo mạch / giả lập ──MQTT (telemetry QoS1, offline-sync QoS1, ack QoS1, heartbeat QoS0)──> Mosquitto ──> svc-iot-device
                                                                               ├──> Mosquitto (aquacare/nodes/{mac}/commands: RELAY, SET_MASK, OFFLINE_SYNC_ACK)
                                                                               ├──> iot_device_schema.telemetry_logs & offline_sync_batches
                                                                               ├──> iot_device_schema.outbox_events ──> RabbitMQ (device.offline, device.sensor-mask.applied, device.telemetry.ingested, device.threshold.breached / recovered)
                                                                               └──> WebSocket /ws/v1/ponds/{pondId}/live (telemetry, device_status, command_result)
```

## Chức năng chính

1. **Ánh xạ MAC sang ao động (OOP-29 / S2-07):**
   - Tiêu thụ sự kiện `pond.mac.bound` (`MacBound`) và `pond.mac.unbound` (`MacUnbound`) từ exchange `aquacare.events` qua các queue durable `svc-iot-device.pond.mac.bound` và `svc-iot-device.pond.mac.unbound` (kèm DLQ `svc-iot-device.pond.mac.bound.dlq`, `svc-iot-device.pond.mac.unbound.dlq`).
   - Không gọi trực tiếp CSDL của `svc-pond-config`; lưu bản sao trạng thái tại `iot_device_schema.device_runtime_states` và chống trùng lặp lũy đẳng theo `eventId` trên `iot_device_schema.processed_events`.
   - Đổi ao của một MAC có hiệu lực ngay với số đo mới mà không cần khởi động lại service; MAC chưa gắn ao sẽ bỏ qua telemetry và không tạo dòng `telemetry_logs`.
   - Khi `MacUnbound` mới hơn tới trước `MacBound` cũ hơn (do 2 queue chạy song song), dịch vụ ghi nhận mốc `binding_updated_at` kèm `logical_pond_id = NULL` để chặn `MacBound` cũ gắn lại MAC vào ao đã gỡ.
2. **Thu nhận Telemetry & lịch sử số đo (OOP-7, OOP-38):**
   - Subscribe `aquacare/nodes/+/telemetry` (QoS 1), kiểm tra payload `MqttTelemetry`. Kênh lạ ngoài `PH`, `TDS`, `TEMP`, `LEVEL` bị bỏ qua; `faults` chỉ nhận khóa thuộc 4 kênh với mã lỗi không rỗng, tối đa 64 ký tự.
   - Nếu một kênh vừa có số đo vừa có mã lỗi, mã lỗi thắng: `measured_value = NULL`, `fault_code = <mã lỗi>` (FR-MON-001); `readings.<kênh> = null` cũng được chấp nhận khi kênh đó có mã lỗi trong `faults`. Gói chỉ có `faults` vẫn được lưu và đẩy WebSocket, nhưng không phát `TelemetryIngested`.
   - Lưu từng kênh vào `telemetry_logs` với khóa lũy đẳng `{mac}:{seq}:{channel_code}` và `record_seq` (bảo vệ khử trùng hai chiều với `offline-sync` bằng `UNIQUE INDEX` `uq_telemetry_logs_mac_channel_recorded_at_seq`), ghi `TelemetryIngested` (`device.telemetry.ingested`) cùng kết quả đánh giá ngưỡng vào `iot_device_schema.outbox_events` trong cùng giao dịch (`TON-01-03`), rồi đẩy WebSocket `type: "telemetry"` sau khi commit (kèm `isOfflineSynced: false` và `faults` nếu có). `TelemetryIngested` chỉ phát khi gói có ít nhất một kênh số đo hợp lệ; `deviceMac` giữ định dạng 12 ký tự hex để tương thích consumer cũ.
   - Cung cấp `GET /api/v1/ponds/{pondId}/telemetry` để đọc lịch sử số đo (xem mục riêng bên dưới).
3. **Đánh giá ngưỡng cảnh báo & chống dao động (OOP-43 / S3-10):**
   - Tiêu thụ lũy đẳng `pond.threshold.updated` (`ThresholdUpdated`) qua queue `svc-iot-device.pond.threshold.updated` (+ `.dlq`) và `pond.sensor-mask.changed` (`SensorMaskChanged`) qua queue `svc-iot-device.pond.sensor-mask.changed` (+ `.dlq`), lưu vào `iot_device_schema.threshold_projection` (`V4__create_threshold_projection.sql`).
   - Khi cập nhật ngưỡng, giữ nguyên `is_sampling_enabled` và bỏ qua sự kiện có `occurredAt` cũ hơn; chỉ xóa `pending_since` khi `min`, `max` hoặc `hold_seconds` thực sự đổi. Khi nhận `SensorMaskChanged(false)`, ngừng so ngưỡng và đặt lại `breach_state = NORMAL`, `pending_since = NULL`.
   - Đánh giá chống dao động (`hold_seconds`) đối xứng hai chiều theo `recordedAt` (cắt theo micro giây khớp `TIMESTAMPTZ`) chỉ trên kênh đang bật và có mẫu hợp lệ (kênh `Hide` vẫn so, kênh `Disable` và mẫu `fault_code` không so). Bỏ đánh giá (kèm log `WARN`, không đẩy `last_evaluated_at`) nếu `recordedAt` vượt quá giờ máy chủ cộng `THRESHOLD_MAX_FUTURE_SKEW_SECONDS` (mặc định `300s`); nếu `last_evaluated_at` đã bị lệch tương lai trước đó thì tự phục hồi khi nhận mẫu hợp lệ. Ghi `ThresholdBreached` (`device.threshold.breached`) và `ThresholdRecovered` (`device.threshold.recovered`) vào `outbox_events` với `aggregate_type = "THRESHOLD"`, `aggregate_id = "{pondId}:{channel}"`.
   - `V5__index_outbox_pending_aggregate.sql` thêm partial index `(aggregate_type, aggregate_id, sequence_no ASC) WHERE status = 'PENDING'`, và `DeviceOutboxRepository.lockNextPendingBatch` lọc theo `e.sequence_no = (SELECT min(earlier.sequence_no) ...)` để giữ tốc độ xả ổn định kể cả khi thống kê PostgreSQL chưa kịp `ANALYZE` sau lúc mất RabbitMQ; lỗi mất kết nối RabbitMQ không tính vào `OUTBOX_MAX_RETRIES` nên sự kiện không bị đẩy sang `FAILED` khi broker dừng lâu.
4. **Giám sát Heartbeat & Phát hiện Offline trong 90 giây (FR-DEV-002, NFR-REL-003):**
   - Subscribe `aquacare/nodes/+/heartbeat` (QoS 0), kiểm tra payload `MqttHeartbeat` (`uptimeSec`, `fwVersion`, `rssi`, tùy chọn `relayBitmap`, `adcMask`).
   - Lưu `last_heartbeat_at`, `current_fw_version`, `last_uptime_sec`, `last_rssi` và chuyển `is_online = true`.
   - Chặn các gói heartbeat đến trễ/trùng lặp/đảo thứ tự (cũ hơn `last_heartbeat_at` hoặc `uptimeSec <= last_uptime_sec` không khớp kịch bản khởi động lại) để tránh nhấp nháy trạng thái hoặc gia hạn `last_heartbeat_at` ngoài ý muốn.
   - Bộ quét định kỳ chuyển các thiết bị có `last_heartbeat_at` quá 90 giây sang `Offline` một cách nguyên tử, ghi đúng **một** sự kiện `DeviceOffline` (`device.offline`) vào `iot_device_schema.outbox_events` trong cùng giao dịch rồi relay lên RabbitMQ (bật Publisher Confirms + FIFO theo `aggregate_id`), đồng thời đẩy `device_status` lên WebSocket. Khi có heartbeat mới trở lại, thiết bị chuyển lại `Online`.
5. **Nhận đồng bộ bù ngoại tuyến không trùng (OOP-42 / S3-06, FR-DEV-002, NFR-REL-002, NFR-REL-004):**
   - Subscribe `aquacare/nodes/+/offline-sync` (QoS 1), kiểm tra chặt payload `MqttOfflineBatch` (`batchId`, `records[]`, tùy chọn `overflowed`, `readings`, `faults`, `feederEvent`). Chấp nhận hợp lệ bản ghi chỉ có `faults` không có `readings`, và chấp nhận an toàn bản ghi chỉ có `feederEvent` mà không làm rớt cả lô; lô sai định dạng chỉ ghi cảnh báo và bỏ qua (không làm mất lô khác, không xác nhận).
   - Khử trùng nguyên tử hai chiều giữa `offline-sync` và live `telemetry` theo `(MAC, recordedAt micro-giây, seq, channel)` qua `UNIQUE INDEX uq_telemetry_logs_mac_channel_recorded_at_seq` (`V6__create_offline_sync_batches.sql`) cùng bảng lũy đẳng `iot_device_schema.offline_sync_batches (device_mac, batch_id)`.
   - Chèn theo từng chunk multi-row `INSERT ... VALUES ... ON CONFLICT DO NOTHING RETURNING *` với `is_offline_synced = true` và đúng `recorded_at` gốc từ bo mạch (hiển thị đúng vị trí thời gian trên `GET /api/v1/ponds/{pondId}/telemetry`), đồng thời ghi hàng loạt `TelemetryIngested(isOfflineSynced = true, correlationId = batchId)` vào `outbox_events` trong cùng giao dịch.
   - **Chỉ phát bản tin xác nhận `MqttOfflineSyncAck` (`cmd: "OFFLINE_SYNC_ACK"`, theo `batchId`) lên `aquacare/nodes/{mac}/commands` (QoS 1) sau khi giao dịch CSDL commit thành công.** Khi CSDL lỗi hoặc MAC chưa gắn ao, tuyệt đối không xác nhận lô.
   - Tuyệt đối không chạy `ThresholdEvaluator` (không phát cảnh báo vượt ngưỡng trễ) cho số đo đồng bộ bù.
6. **Lệnh rơ-le thủ công, mặt nạ kênh `SET_MASK` & ACK (OOP-41 / S3-02, FR-DEV-001, FR-POND-003):**
   - `POST /api/v1/ponds/{pondId}/relays/{relay}` (`PUMP` | `AERATOR`, bắt buộc header `Idempotency-Key` UUID, body `{"on": true|false}`, kiểm chủ ao fail-closed): trả `202 Accepted` (`RelayCommandResponse`, `status: "PENDING"`), phát lệnh MQTT QoS 1 tới `aquacare/nodes/{mac}/commands` (`clientId` outbound riêng `<clientId>-cmd`), và đẩy `command_result` lên WebSocket. Ao chưa gắn bo hoặc bo đang offline trả `409`; trùng `Idempotency-Key` cùng nội dung trả lại lệnh cũ (lũy đẳng), khác nội dung trả `409 IDEMPOTENCY_KEY_REUSED`; broker MQTT lỗi trả `503 MQTT_UNAVAILABLE` (không dùng `504` theo QD-02-04).
   - Tái dùng queue `svc-iot-device.pond.sensor-mask.changed` (kèm DLQ, bảng lũy đẳng `command_processed_events` và hộp thư chờ `pending_mask_events`, `V7__device_commands_and_mask_sync.sql`):
     - Nếu `SensorMaskChanged` đến trước `MacBound` (hoặc trước khi `device_runtime_states` cập nhật liên kết), sự kiện được **lưu bền vững vào `iot_device_schema.pending_mask_events`** (không đẩy vào DLQ và không đánh dấu đã xử lý sớm).
     - Ngay khi `MacBound` tới (kể cả đến muộn hàng phút hoặc sau khi khởi động lại service), `handleMacBound` tự động xả toàn bộ `pending_mask_events` khớp `(device_mac, pond_id)` theo thứ tự `occurred_at ASC` trong cùng giao dịch, cập nhật `desired_adc_mask` + `PENDING_SYNC` để giữ nhất quán với `threshold_projection`, rồi gửi ngay `SET_MASK` nếu bo online hoặc chờ heartbeat nếu bo offline.
   - Subscribe `aquacare/nodes/+/ack` (QoS 1): cập nhật `relay_bitmap` / `active_adc_mask` khi nhận `APPLIED`/`DUPLICATE` trong hạn 3 giây (phát sự kiện `device.sensor-mask.applied` qua Outbox cho `SET_MASK`); bỏ qua ACK đến trễ, ACK của lệnh cũ đã bị thay thế (`SUPERSEDED`) hoặc đã kết thúc.
   - Bộ quét timeout (`CommandTimeoutScheduler`, mặc định 250ms, hạn ACK 3000ms): chuyển lệnh quá hạn sang `TIMEOUT`, **giữ nguyên trạng thái rơ-le / mặt nạ đã xác nhận gần nhất**, và đẩy `command_result` + `device_status` lên WebSocket.
7. **Cung cấp trạng thái kết nối & kết quả lệnh cho Web (FR-MON-001, FR-DEV-001):**
   - **WebSocket `/ws/v1/ponds/{pondId}/live`:** ngay sau bản tin `auth` hợp lệ, gửi ảnh chụp `type: "device_status"` (kèm `activeAdcMask`, `desiredAdcMask`, `maskSyncStatus`, `relayBitmap`, `relays`), và tiếp tục đẩy `device_status` / `command_result` mỗi khi có heartbeat, đổi trạng thái, gửi lệnh, nhận ACK hoặc timeout.

## API lịch sử số đo (OOP-38 / LOI-02-02)

`GET /api/v1/ponds/{pondId}/telemetry?channel={PH|TDS|TEMP|LEVEL}&from={ISO-8601}&to={ISO-8601}`

- `from`, `to` bắt buộc, có múi giờ (`Z` hoặc `±HH:mm`), năm `1970..9999`; biên truy vấn đóng `[from, to]`.
- `from >= to` trả `422 INVALID_TIME_RANGE`; khoảng `> 366 ngày` trả `422 TIME_RANGE_TOO_LARGE`; thiếu/sai `channel`, `from`, `to` trả `422 VALIDATION_ERROR`.
- Không phải chủ ao, hoặc `pondId` không tồn tại/sai UUID, trả `403 FORBIDDEN` (fail-closed từ OOP-27). Ao hợp lệ chưa có mẫu trả `200 []`; kênh đã tắt vẫn trả lịch sử cũ (hoặc `[]`), không trả `409`.
- Mỗi phần tử luôn có 4 khóa `recordedAt`, `value`, `isOfflineSynced`, `faultCode`; `value` là `null` khi mẫu chỉ báo lỗi đầu dò.
- Chính sách gộp mẫu:
  - `<= 1h`: thô nếu `<= 1000` mẫu, ngược lại bucket bội 60 giây (tối thiểu 60 giây).
  - `1h..24h`: thô nếu `<= 1000` mẫu, ngược lại bucket 5 phút (tối đa 289 điểm).
  - `24h..7d`: bucket 30 phút; `7d..30d`: bucket 2 giờ; `> 30d`: bucket bội 1 giờ để tối đa 360 điểm.
  - Khi gộp: `value` là trung bình các mẫu không lỗi, `isOfflineSynced` là OR của bucket, `faultCode` là mã lỗi mới nhất.
- Migration `V3__add_telemetry_fault_code.sql` cho phép `measured_value NULL`, thêm `fault_code VARCHAR(64)` và covering index `(logical_pond_id, channel_code, recorded_at DESC) INCLUDE (measured_value, is_offline_synced, fault_code)`.

## Giữ kết nối WebSocket qua Kong (OOP-38 / TON-02-07)

`WsKeepaliveScheduler` kiểm tra định kỳ (mặc định 5 giây); nếu hàng đợi gửi của một phiên rỗng và phiên đã im lặng ít nhất `WS_KEEPALIVE_INTERVAL_MS` (mặc định 25 giây), `LiveTelemetryHub` xếp RFC 6455 `PingMessage` vào đúng executor đơn luồng của phiên đó. Nhờ vậy kết nối vẫn có khung server → client dưới 30 giây, không bị Kong (`read_timeout: 60000`) cắt khi bo mạch Offline quá 60 giây.

## Chạy trên máy cá nhân

Dùng JDK 21. Chép `.env.example` trong thư mục dịch vụ thành `.env`, điền thông tin kết nối PostgreSQL, RabbitMQ và MQTT.
Dịch vụ yêu cầu `DB_PASSWORD` (hoặc `DB_PASSWORD_IOT_DEVICE`) và `MQTT_PASSWORD` có giá trị.
Flyway quản lý migration `V1__create_telemetry_logs.sql`, `V2__create_device_runtime_states.sql`, `V3__add_telemetry_fault_code.sql`, `V4__create_threshold_projection.sql`, `V5__index_outbox_pending_aggregate.sql`, `V6__create_offline_sync_batches.sql` và `V7__device_commands_and_mask_sync.sql`.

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
| `WS_KEEPALIVE_INTERVAL_MS` | `25000` (phải `> 0`; tổng với `WS_KEEPALIVE_CHECK_INTERVAL_MS` phải `<= 55000` để chừa dự phòng dưới Kong `read_timeout: 60000`) |
| `WS_KEEPALIVE_CHECK_INTERVAL_MS` | `5000` (phải `> 0`; tổng với `WS_KEEPALIVE_INTERVAL_MS` phải `<= 55000`) |
| `HEARTBEAT_OFFLINE_TIMEOUT_SECONDS` | `90` (phải `> 0`) |
| `HEARTBEAT_OFFLINE_CHECK_INTERVAL_MS` | `5000` (phải `> 0`) |
| `HEARTBEAT_REBOOT_TOLERANCE_SECONDS` | `5` (phải `>= 0`) |
| `HEARTBEAT_DETECTOR_ENABLED` | `true` |
| `THRESHOLD_MAX_FUTURE_SKEW_SECONDS` | `300` (phải `>= 0`) |
| `OUTBOX_EXCHANGE`, `OUTBOX_POLL_DELAY_MS`, `OUTBOX_BATCH_SIZE`, `OUTBOX_MAX_RETRIES`, `OUTBOX_BASE_RETRY_DELAY_SECONDS`, `OUTBOX_MAX_RETRY_DELAY_SECONDS`, `OUTBOX_PUBLISH_CONFIRM_TIMEOUT_MS`, `OUTBOX_RELAY_ENABLED` | `aquacare.events`, `500`, `50`, `50`, `2`, `60`, `5000`, `true` |
| `COMMAND_ACK_TIMEOUT_MS`, `COMMAND_TIMEOUT_CHECK_INTERVAL_MS`, `COMMAND_MQTT_PUBLISH_TIMEOUT_MS`, `COMMAND_TIMEOUT_DETECTOR_ENABLED` | `3000`, `250`, `2000`, `true` |
| `SERVER_PORT` | `8083` |

## Định dạng bản tin WebSocket `/ws/v1/ponds/{pondId}/live`

Hợp đồng chính thức của kênh WebSocket (server `ws-gateway`, các bản tin `WsAuthRequest`, `WsTelemetry`, `WsDeviceStatus`, `WsCommandResult`, mã đóng và Ping keepalive) nằm tại [`contracts/asyncapi.yaml`](../../contracts/asyncapi.yaml), kênh `/ws/v1/ponds/{pondId}/live`. Phần dưới tóm tắt các điểm chính.

Sau khi client gửi `{"type":"auth","token":"<JWT>"}`:

- Bản tin số đo (`type: "telemetry"`): giữ nguyên `deviceMac` 12 ký tự hex viết hoa để tương thích OOP-9, bổ sung `isOfflineSynced: false` và `faults` (chỉ có khi bản tin có mã lỗi; kênh bị lỗi bị bỏ khỏi `readings`):

```json
{
  "type": "telemetry",
  "pondId": "11111111-1111-4111-8111-111111111111",
  "deviceMac": "A1B2C3D4E5F6",
  "seq": 42,
  "recordedAt": "2026-12-22T01:30:00Z",
  "isOfflineSynced": false,
  "readings": { "TDS": 210.0, "TEMP": 27.5, "LEVEL": 80.0 },
  "faults": { "PH": "PROBE_OPEN" }
}
```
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
- `DeviceOffline` (`aggregate_type = DEVICE`), `SensorMaskApplied` (`aggregate_type = DEVICE`), `TelemetryIngested` (`aggregate_type = TELEMETRY`, sửa `TON-01-03`, gồm cả luồng live và đồng bộ bù `isOfflineSynced = true`), `ThresholdBreached` và `ThresholdRecovered` (`aggregate_type = THRESHOLD`) đều đi qua Transactional Outbox (`iot_device_schema.outbox_events`) tách `aggregate_type` để không chặn FIFO lẫn nhau.
- Đồng bộ bù ngoại tuyến (`is_offline_synced = true`, khử trùng hai chiều theo `(MAC, recordedAt, seq)`, xác nhận `OFFLINE_SYNC_ACK` theo `batchId`) đã triển khai ở OOP-42 (`V6__create_offline_sync_batches.sql`); bản ghi `feederEvent` trong lô bù hiện được chấp nhận an toàn và sẽ lưu xung cho ăn từ Sprint 5.
- Lệnh rơ-le thủ công (`RELAY`), mặt nạ kênh `SET_MASK` (kèm hộp thư chờ `pending_mask_events` & `PENDING_SYNC`), ACK timeout 3 giây và WebSocket `command_result` đã triển khai ở OOP-41 (`V7__device_commands_and_mask_sync.sql`).
