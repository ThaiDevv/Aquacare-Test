# Hợp đồng giao tiếp AquaCare

Bản **0.2.0** giữ các giao tiếp Sprint 1 và bổ sung hợp đồng cho Sprint 2–4 (OOP-25). `openapi.yaml` bản **0.2.1** thêm giá trị `CAMERA_ERROR` cho `endReason` của phiên cho ăn (OOP-34), bản **0.2.2** thêm thao tác gỡ bo theo MAC đã xác nhận (OOP-30), bản **0.2.3** hoàn thiện API lịch sử số đo và cho phép `TelemetryPoint.value` là `null` khi có `faultCode` (OOP-38), bản **0.2.4** bổ sung `notifyChannels` và làm rõ cập nhật ngưỡng trên `PATCH /ponds/{pondId}/sensors/{channel}` (OOP-43), và bản **0.2.5** cập nhật `POST /ponds/{pondId}/relays/{relay}` trả `202 RelayCommandResponse` kèm mã lỗi `503 MQTT_UNAVAILABLE` và bỏ `504` theo QD-02-04 (OOP-41). `asyncapi.yaml` bản **0.2.2** bổ sung bản tin xác nhận lô đồng bộ bù `MqttOfflineSyncAck` (`cmd: OFFLINE_SYNC_ACK`, theo `batchId`) trên `aquacare/nodes/{mac}/commands` (QoS 1) sau khi `svc-iot-device` đã commit CSDL và bổ sung `faults` tùy chọn trong `MqttOfflineBatch` (OOP-42); bản **0.2.3** bổ sung sự kiện `device.sensor-mask.applied` (`SensorMaskApplied`), trường tùy chọn `relayBitmap`/`adcMask` trong `MqttHeartbeat`/`MqttAck`, trạng thái rơ-le & mặt nạ trong `WsDeviceStatus` và bản tin WebSocket `WsCommandResult` (`type: command_result`) cho lệnh rơ-le và `SET_MASK` (OOP-41). Bản **0.2.1** bổ sung kênh WebSocket `/ws/v1/ponds/{pondId}/live` và mô tả gói MQTT chỉ báo lỗi, cho phép `readings.<kênh> = null` khi kênh đó có mã lỗi (OOP-38). Quy trình thay đổi hợp đồng nằm ở [SRS, Phụ lục D.2](../docs/SRS.md).

| Tệp | Phạm vi |
|---|---|
| [OpenAPI 3.1](./openapi.yaml) | SPA gọi REST qua Kong với tiền tố `/api/v1`. Mỗi operation ghi service nhận yêu cầu ở `x-service`. |
| [AsyncAPI 2.6](./asyncapi.yaml) | Sự kiện RabbitMQ trên exchange `aquacare.events` và bản tin MQTT giữa `svc-iot-device` với bo mạch. |

## REST

Bản **0.2.5** cập nhật `POST /ponds/{pondId}/relays/{relay}` (OOP-41, FR-DEV-001, QD-02-04): trả `202 Accepted` kèm `RelayCommandResponse` (`commandId`, `status: PENDING`, `timeoutAt`, `relays`), bổ sung `503 MQTT_UNAVAILABLE` khi broker MQTT lỗi và bỏ `504` (kết quả ACK hoặc quá hạn 3 giây đẩy qua WebSocket `command_result`). Bản **0.2.4** bổ sung `notifyChannels` cho `PATCH /ponds/{pondId}/sensors/{channel}` (OOP-43). Bản **0.2.3** hoàn thiện `GET /ponds/{pondId}/telemetry` (OOP-38, FR-MON-001): `from`/`to` ISO-8601 có múi giờ, biên đóng `[from, to]`, tối đa 366 ngày, gộp mẫu theo khoảng truy vấn, trả `value: null` kèm `faultCode` cho mẫu lỗi đầu dò và fail-closed `403` khi không phải chủ ao hoặc `pondId` không tồn tại/sai định dạng. Bản **0.2.2** bổ sung thao tác gỡ bo theo MAC đã xác nhận (OOP-30, FR-POND-001). API cũ vẫn phục vụ các client trước đây.

Chỉ đăng ký, đăng nhập, làm mới token và xem gói thiết bị được gọi công khai. Các thao tác khác cần `Authorization: Bearer <JWT>`. Kong kiểm tra JWT, service kiểm tra vai trò và quyền sở hữu.

| Chức năng | Phương thức và đường dẫn | Quy ước |
|---|---|---|
| Tài khoản | `POST /auth/register`, `POST /auth/logout`, `GET /auth/me` | Đăng ký bằng `email`, `password`, `fullName`. Server cấp vai trò `CUSTOMER`. Đăng xuất thu hồi `refreshToken` của phiên hiện tại. |
| Hồ sơ ao | `PATCH`, `DELETE /ponds/{pondId}` | PATCH chỉ nhận thông tin hồ sơ. Xóa ao đang gắn bo đồng thời gỡ MAC. |
| Liên kết bo | `PUT`, `DELETE /ponds/{pondId}/mac` | PUT nhận `deviceMac`. Gỡ MAC cũ trước khi đổi bo. Khi đã gỡ, phản hồi `Pond` bỏ trường `deviceMac`. `POST /ponds` vẫn yêu cầu MAC như Sprint 1. |
| Gỡ bo đã xác nhận | `DELETE /ponds/{pondId}/mac/{expectedMac}` | Khóa hồ sơ ao và so sánh MAC trong cùng giao dịch. Khớp trả 204. Nếu đã đổi bo hoặc ao không còn bo, trả 409 `MAC_BINDING_CHANGED` và không phát `MacUnbound`. |
| Lịch rơ-le | `GET`, `PUT /ponds/{pondId}/relay-schedules/{relay}` | Chỉ `PUMP` và `AERATOR`. PUT kèm `Idempotency-Key`, thay toàn bộ lịch của một rơ-le. GET trả lịch đã lưu. |
| Lệnh rơ-le thủ công | `POST /ponds/{pondId}/relays/{relay}` | Chỉ `PUMP` và `AERATOR`, bắt buộc `Idempotency-Key` UUID. Trả `202 RelayCommandResponse` (`PENDING`); kết quả ACK/timeout báo qua WebSocket `command_result`. Lỗi MQTT trả `503 MQTT_UNAVAILABLE`. |
| Camera | `POST /ponds/{pondId}/camera/token` | Chủ ao nhận token theo ao, thời điểm hết hạn và URL Media Gateway cho WebRTC và LL-HLS. |
| Firmware | `GET`, `POST /devices/firmware-releases` | ADMIN gửi tệp đã ký dạng multipart và `X-Step-Up-Token` có mục đích `OTA_RELEASE`. GET trả các bản đã phát hành. |
| Tiến trình OTA | `POST /devices/{mac}/ota-jobs`, `GET /devices/{mac}/ota-jobs/{jobId}` | Gửi `releaseId` lấy từ bản phát hành. Dùng `id` trong phản hồi 202 làm `jobId`, kể cả khi cần tra cứu lỗi hoặc rollback. |
| Gói thiết bị | `GET /packages`, `GET /packages/{packageId}` | Dùng `id` của gói làm `packageId` khi đặt hàng. |
| Cảnh báo | `GET /alerts` | Giữ phản hồi dạng mảng và bộ lọc `pondId`, bổ sung `from`, `to`, `severity`. Chỉ trả cảnh báo của chủ ao. |
| Lịch sử số đo | `GET /ponds/{pondId}/telemetry` | Bắt buộc `channel` (`PH`, `TDS`, `TEMP`, `LEVEL`) và `from`, `to` ISO-8601 có múi giờ. Biên đóng `[from, to]`, `from < to`, tối đa 366 ngày; mẫu lỗi có `value: null` và `faultCode`. |

Mỗi thao tác liệt kê mã lỗi áp dụng. `401` biểu thị xác thực thất bại, `403` là thiếu quyền, `404` là không tìm thấy tài nguyên và `422` là dữ liệu không hợp lệ. Khi gắn bo, MAC sai định dạng hoặc ngoài danh mục trả `422`. Liên kết xung đột trả `409`.

## Sự kiện, WebSocket và lệnh xuống bo

`asyncapi.yaml` bản **0.2.1** là nguồn chân lý cho kênh WebSocket `/ws/v1/ponds/{pondId}/live` qua server `ws-gateway`: client gửi `WsAuthRequest` (`{"type":"auth","token":"<JWT>"}`) và nhận `oneOf` gồm `WsTelemetry` (đủ 4 kênh `PH`, `TDS`, `TEMP`, `LEVEL`, kèm `faults` khi có lỗi và `isOfflineSynced`) hoặc `WsDeviceStatus`. Kênh này ghi rõ mã đóng `1007`/`1008`, HTTP `403` khi sai `Origin` và RFC 6455 Ping giữ kết nối mặc định mỗi 25 giây (kiểm tra mỗi 5 giây, bắt buộc tổng hai chu kỳ `<= 55000` ms).

Tên channel RabbitMQ chính là routing key. Mỗi sự kiện có bốn trường của `EventEnvelope` ở cấp ngoài cùng cùng với dữ liệu nghiệp vụ. Service phát ghi Outbox trong giao dịch nghiệp vụ. Consumer xử lý lũy đẳng theo `eventId` và chuyển sự kiện lỗi vào `<service>.<event>.dlq`.

| Routing key | `eventType` | Bên phát → bên nhận |
|---|---|---|
| `commerce.device.provisioned` | `DeviceProvisioned` | `svc-commerce-ops` → `svc-pond-config` cập nhật danh mục MAC. Sprint 2 dùng dữ liệu nạp sẵn. Sự kiện `DeviceInstalled` vẫn ghi nhận nghiệm thu lắp đặt. |
| `pond.mac.bound` | `MacBound` | `svc-pond-config` → `svc-iot-device` cập nhật ánh xạ MAC sang ao. |
| `pond.mac.unbound` | `MacUnbound` | `svc-pond-config` → `svc-iot-device` gỡ đúng cặp ao và MAC. |
| `pond.relay-schedule.changed` | `RelayScheduleChanged` | `svc-pond-config` → `svc-iot-device` chuyển lịch xuống bo đang gắn với ao. |
| `pond.sensor-mask.changed` | `SensorMaskChanged` | `svc-pond-config` → `svc-iot-device` chuyển sang lệnh `SET_MASK` (hoặc giữ `PENDING_SYNC` khi bo offline). |
| `device.sensor-mask.applied` | `SensorMaskApplied` | `svc-iot-device` → `svc-pond-config` báo bo đã ACK mặt nạ ADC mới (`adcMask`, `commandId`). |

Mỗi lần liên kết thực sự thay đổi chỉ phát một sự kiện gắn hoặc gỡ và ghi audit tương ứng. Ví dụ bản tin trên `pond.mac.bound` khi tạo ao thành công

```json
{
  "eventId": "72867242-b244-40bc-876d-45d04712a818",
  "eventType": "MacBound",
  "occurredAt": "2026-12-21T08:00:00Z",
  "correlationId": "pond-create-42",
  "pondId": "80c87585-ea4a-4da2-bef9-e433fdfe63b1",
  "deviceMac": "A1:B2:C3:D4:E5:F6"
}
```

REST và các sự kiện mới dùng MAC viết hoa có dấu hai chấm. Khi tạo topic MQTT, `svc-iot-device` bỏ dấu hai chấm. Chỉ service này có quyền gửi lệnh vào `aquacare/nodes/{mac}/commands` (QoS 1).

Ví dụ lệnh trên `aquacare/nodes/A1B2C3D4E5F6/commands` cho bơm chạy 10 phút lúc 06:30 giờ Việt Nam vào thứ Hai, Tư và Sáu

```json
{
  "cmd": "SET_RELAY_SCHEDULE",
  "commandId": "5c60945a-a186-422c-a075-8248d2157230",
  "relay": "PUMP",
  "schedules": [
    { "startTime": "06:30", "durationSeconds": 600, "daysOfWeek": [1, 3, 5] }
  ]
}
```

REST, sự kiện và MQTT dùng cùng mảng `schedules`. Mảng rỗng xóa lịch của rơ-le được chọn. Phản hồi HTTP 202 xác nhận service đã lưu lịch. Bo lưu lịch để chạy ngoại tuyến và trả ACK theo `commandId` trên `aquacare/nodes/{mac}/ack`. Gửi lại cùng lệnh phải giữ nguyên `commandId`.

Lịch máy cho ăn thuộc `FeedingProfile.feederTimers`. Lệnh xả từ cloud đi qua `feeding.pulse.requested` và mang `commandId` để bo chống lặp.

## Kiểm tra hợp đồng

Chạy từ thư mục gốc với Node.js 24 theo [workflow CI](../.github/workflows/build.yml).

```bash
npx --yes @redocly/cli@1.25.0 lint contracts/openapi.yaml
CI=true npx --yes @asyncapi/cli@6.3.1 validate contracts/asyncapi.yaml
```

Hai lệnh trên kiểm tra tài liệu. Để kiểm tra dữ liệu, dùng bộ kiểm JSON Schema có phân giải `$ref` từ gốc tệp. Chọn `requestBody.content` theo loại nội dung cho REST hoặc `components.messages.<tên>.payload` cho AsyncAPI. Hai mẫu trên phải hợp lệ. Xóa `eventId` khỏi mẫu đầu hoặc đổi `durationSeconds` thành chuỗi `"600"` ở mẫu sau phải bị từ chối.
