# OOP-37 · Cấu hình cảm biến và bố cục ao

Dùng JWT của chủ ao qua Kong với tiền tố `/api/v1`. Flyway V3 thêm
`dashboard_widgets`. V1 đã tạo hai cờ độc lập trong `sensor_configs`.

## PATCH /ponds/{pondId}/sensors/{channel}

Gửi header `Idempotency-Key` dạng UUID cho mọi PATCH, kể cả ẩn và hiện.
Thiếu khóa hoặc sai định dạng trả 422. Client OOP-45 truyền `idempotencyKey`
và `patchPondsSensorsRequest` vào `patchPondsSensors`. Tạo khóa mới cho mỗi
thao tác, dùng lại khóa và nội dung cũ nếu thử lại sau lỗi mạng.

Sau khi khóa ao và kiểm tra chủ sở hữu, service tra khóa theo người dùng, ao
và kênh. Flyway V4 tạo `sensor_patch_results` để lưu yêu cầu đã chuẩn hóa và
kết quả thành công cùng giao dịch với cấu hình và Outbox. Cùng khóa nhưng
khác nội dung trả 409 IDEMPOTENCY_KEY_REUSED. Gửi lại đúng yêu cầu trả kết
quả ban đầu. Dùng GET để đọc trạng thái mới nhất nếu đã có thay đổi khác.
Bản ghi được giữ đến khi xóa ao.

Kênh hỗ trợ gồm PH, TEMP, TDS và LEVEL. Trường bị bỏ qua giữ giá trị cũ.

| Thao tác | JSON | Kết quả |
|---|---|---|
| Ẩn thẻ | `{"isHidden":true}` | Giữ nguyên lấy mẫu, không thêm Outbox |
| Hiện thẻ | `{"isHidden":false}` | Giữ nguyên lấy mẫu |
| Tắt PH hoặc TEMP | `{"isSamplingEnabled":false,"confirmSafetyProfileChange":true}` | Yêu cầu người dùng xác nhận trước khi gửi |
| Tắt TDS hoặc LEVEL | `{"isSamplingEnabled":false}` | Không cần xác nhận hồ sơ |
| Bật lại | `{"isSamplingEnabled":true}` | Giữ nguyên hiển thị |
| Cài ngưỡng | `{"threshold":{"min":6.8,"max":7.8,"holdSeconds":60}}` | Phát `ThresholdUpdated`, không cần gắn bo |
| Đổi kênh thông báo | `{"notifyChannels":["WEB_PUSH","EMAIL"]}` | Lưu chuẩn hóa, không phát `ThresholdUpdated` |

Khi tắt PH hoặc TEMP, giao diện cần giải thích kênh đó sẽ bị loại khỏi kiểm tra
an toàn cho ăn. Nếu thiếu xác nhận, API trả 409 SAFETY_CONFIRMATION_REQUIRED
và không áp dụng cả thay đổi hiển thị gửi cùng. Đổi lấy mẫu ở ao chưa gắn bo
trả 409 NO_BOUND_DEVICE vì sự kiện cần deviceMac. Ẩn/hiện vẫn dùng được.

HTTP 200 trả cấu hình kênh. Khi trạng thái lấy mẫu thực sự đổi, cùng giao dịch
ghi PENDING_SYNC và một SensorMaskChanged với routing key pond.sensor-mask.changed.
Khóa ao tuần tự hóa các thay đổi. Gửi lại cùng trạng thái không thêm sự kiện.
Mỗi lần tắt có audit SENSOR_DISABLED. Đổi lấy mẫu PH/TEMP có thêm audit
SAFETY_PROFILE_CHANGED cho cả hai chiều. Consumer cần khử trùng theo eventId
khi RabbitMQ phát lại. Gửi lệnh và ACK thuộc S3-02.

### Ngưỡng cảnh báo và kênh thông báo (OOP-43 / S3-10)

- `threshold` chấp nhận `min`, `max` (số hữu hạn, `min < max`) và `holdSeconds` (tùy chọn, số nguyên `>= 0`; bỏ trống thì giữ giá trị hiện tại). Dải đo theo SRS v1.4: `PH` `0–14`, `TDS` `0–1000 ppm`, `TEMP` `0–60 °C`, `LEVEL` `0–100 %`. Sai dải, `min >= max`, `holdSeconds < 0` hoặc gửi `null`/trường lạ trả `422`.
- Khi `threshold` thực sự đổi, ghi `ThresholdUpdated` (`pond.threshold.updated`) qua Outbox trong cùng giao dịch; không yêu cầu bo mạch đã gắn và không đổi `syncStatus`. Khi tạo ao mới (`POST /api/v1/ponds`), hệ thống cũng phát 4 sự kiện `ThresholdUpdated` mặc định từ `PondProfileFactory`.
- **Đồng bộ một lần cho ao tạo trước `OOP-43`:** Flyway V5 tạo `projection_sync_state` (`iot_threshold_projection_v1`). `ThresholdProjectionBackfill` luôn chờ RabbitMQ có sẵn cả hai queue `svc-iot-device.pond.threshold.updated` và `svc-iot-device.pond.sensor-mask.changed` (kể cả khi CSDL đang trống), rồi ghi một lần `SensorMaskChanged(false)` (không ghi audit) cho mọi kênh đang tắt có gắn bo và `ThresholdUpdated` cho mọi kênh dùng `occurredAt = sensor_configs.updated_at` (giới hạn không vượt quá giờ máy chủ) để không ghi đè cập nhật mới hơn. Khi gắn bo (`PUT /ponds/{pondId}/mac`), hệ thống cũng phát lại `SensorMaskChanged(false)` (không ghi audit) cho các kênh đang tắt. Nếu cần đồng bộ lại sau khi tạo mới `iot_device_schema`, đặt `UPDATE pond_config_schema.projection_sync_state SET completed_at = NULL WHERE sync_name = 'iot_threshold_projection_v1';` rồi khởi động lại service.
- Lỗi mất kết nối RabbitMQ trong `OutboxRelayProcessor` không tăng `retry_count` và không chuyển sự kiện sang `FAILED` (tránh mất `ThresholdUpdated` / `SensorMaskChanged` khi broker dừng lâu).
- `notifyChannels` chấp nhận mảng các giá trị `WEB_PUSH`, `EMAIL`, `MESSAGING` (cho phép `[]`), tự khử trùng và sắp xếp chuẩn hóa theo thứ tự enum để ổn định `Idempotency-Key`. Phản hồi `SensorChannelConfig` (`GET /ponds`, `GET /ponds/{pondId}`, `PATCH`) đã trả thêm `notifyChannels` (bỏ qua khi phát lại bản ghi V4 cũ của OOP-37 chưa có trường này).
- Bản ghi cũ của OOP-37 trong `sensor_patch_results` (V4) tiếp tục tương thích ngược vì các trường mới (`threshold`, `notifyChannels`) dùng `NON_NULL` khi tuần tự hóa JSONB.

## PUT /ponds/{pondId}/layout

Gửi toàn bộ danh sách, ví dụ

```json
[{"widgetType":"SENSOR","targetCode":"PH","x":0,"y":0,"w":2,"h":1}]
```

HTTP 204 khi lưu. Gửi [] để xóa bố cục. Tọa độ nguyên không âm, kích thước
nguyên dương. Trùng id trong ao, thẻ chồng lấn hoặc dữ liệu sai trả 422.
GET /ponds/{pondId} trả sensors và layout. Kiểm tra bằng cách lưu hai bố cục
khác nhau, xóa một bố cục rồi đọc lại cả hai ao. Tài khoản CUSTOMER khác
chủ ao phải nhận 403 khi truy cập hoặc sửa ao.

## Kiểm thử gửi lại sau khi trạng thái đã đổi

1. Chọn ao thử đã gắn bo và đang bật PH. Ghi lại số sự kiện của ao trước khi thử.
2. Tắt PH có xác nhận bằng UUID A, bật lại bằng UUID B rồi gửi lại đúng A.
3. Cả ba PATCH trả 200. Phản hồi cuối có isSamplingEnabled=false vì đó là kết quả A.
   GET ao phải trả PH đang bật. Outbox chỉ tăng hai SensorMaskChanged (false, true),
   một SENSOR_DISABLED và hai SAFETY_PROFILE_CHANGED trong các sự kiện audit.
4. Thử lại A sau restart, số sự kiện phải giữ nguyên. Dùng A để bật PH phải trả 409.
   Dùng tài khoản khác thử lại A trên ao này phải trả 403.
5. Gửi đồng thời nhiều bản sao của cùng một thao tác tắt với UUID mới và kiểm tra
   chỉ có một sự kiện tắt. Bật lại bằng UUID mới sau khi thử.
