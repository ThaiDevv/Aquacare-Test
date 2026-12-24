# svc-iot-device (OOP-7)

Cửa ngõ duy nhất giữa hệ thống và bo mạch. Ở Sprint 1, service làm một việc: nhận số đo và đưa lên hệ thống.

```
bo mạch / giả lập ──MQTT──> Mosquitto ──> svc-iot-device ──> iot_device_schema.telemetry_logs
                                                         ├──> WebSocket /ws/v1/ponds/{pondId}/live
                                                         └──> RabbitMQ aquacare.events (device.telemetry.ingested)
```

1. Subscribe `aquacare/nodes/+/telemetry` (QoS 1). Kiểm tra payload theo `MqttTelemetry` trong [`contracts/asyncapi.yaml`](../../contracts/asyncapi.yaml).
2. Lưu mỗi kênh trong `readings` thành một dòng `telemetry_logs`, với `idempotency_key = {mac}:{seq}:{channel_code}`. Bản tin trùng khóa bị bỏ qua.
3. Đẩy số đo tới các client WebSocket đang xem ao đó.
4. Phát sự kiện `TelemetryIngested`.

Các lớp theo SRS B.5.2 mục (3): `TelemetryIngestor`, `LiveTelemetryHub` (Observer), `TelemetryLogRepository` (Repository).

## Chạy trên máy cá nhân

Dùng JDK 21. Chép `.env.example` trong thư mục dịch vụ thành `.env`, điền thông tin kết nối PostgreSQL, RabbitMQ và MQTT.
Dịch vụ yêu cầu `DB_PASSWORD` (hoặc `DB_PASSWORD_IOT_DEVICE`) và `MQTT_PASSWORD` có giá trị.
Mẫu này giả định CSDL đã chạy migration V1 của OOP-3. Với CSDL mới, bật Flyway và cấu hình tài khoản migration theo [hướng dẫn Java](../README.md).

Từ thư mục gốc của repo, chạy

```sh
mvn -f services/pom.xml -pl svc-iot-device -am verify
java -jar services/svc-iot-device/target/svc-iot-device.jar
```

Kiểm tra `http://localhost:8083/health/ready`. Docker dùng thư mục `services` làm build context.
Compose kết nối tới `mqtt-broker:1883` và `event-bus:5672` trong mạng dùng chung. Cần cung cấp tài khoản tương ứng cho Compose.
Khi chạy trực tiếp trên máy, dùng broker OOP-6 mở cổng 1883. Trường `faults` trong bản tin có số đo hợp lệ được chuyển tới dashboard OOP-9.

| Biến môi trường | Mặc định |
|---|---|
| `DB_URL`, `DB_USER`, `DB_PASSWORD` | Nếu thiếu `DB_URL`, dịch vụ ghép URL từ `DB_HOST`, `DB_PORT`, `DB_NAME` và `DB_SSLMODE`. Tài khoản và mật khẩu dự phòng lấy từ `DB_USERNAME` và `DB_PASSWORD_IOT_DEVICE`. |
| `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_USERNAME`, `RABBITMQ_PASSWORD`, `RABBITMQ_VHOST` | `localhost`, `5672`, `guest`, `guest`, `/` |
| `MQTT_URL`, `MQTT_USERNAME`, `MQTT_PASSWORD`, `MQTT_CLIENT_ID` | `tcp://localhost:1883`, `svc-iot-device`, bắt buộc, `svc-iot-device` |
| `WS_ALLOWED_ORIGIN_PATTERNS` | `http://localhost:[*],http://127.0.0.1:[*]` |
| `SERVER_PORT` | `8083` |

**Ánh xạ MAC → ao** đang là cấu hình tạm trong `application.yml` (`aquacare.pond-by-mac`). Sprint 2 sẽ lấy từ svc-pond-config. Mặc định có hai bo mạch giả lập của OOP-6:

| MAC | pondId |
|---|---|
| `A1B2C3D4E5F6` | `11111111-1111-4111-8111-111111111111` |
| `B1B2C3D4E5F6` | `22222222-2222-4222-8222-222222222222` |

Thêm MAC khác bằng biến môi trường, ví dụ `AQUACARE_PONDBYMAC_C1C2C3D4E5F6=<uuid>`. Telemetry từ MAC chưa có trong bảng bị bỏ và ghi cảnh báo.

## WebSocket `/ws/v1/ponds/{pondId}/live`

Client mở kết nối (qua Kong: `wss://<host>/ws/v1/ponds/{pondId}/live`), rồi gửi bản tin đầu tiên:

```json
{ "type": "auth", "token": "<JWT>" }
```

Sau đó, mỗi khi ao có số đo mới, server gửi xuống:

```json
{
  "type": "telemetry",
  "pondId": "11111111-1111-4111-8111-111111111111",
  "deviceMac": "A1B2C3D4E5F6",
  "seq": 1797500000,
  "recordedAt": "2026-12-16T11:05:14.767Z",
  "readings": { "PH": 7.21, "TDS": 351.0, "TEMP": 28.0, "LEVEL": 80.2 }
}
```

`readings` chỉ gồm các kênh bo mạch gửi trong bản tin đó, thuộc `PH`, `TDS`, `TEMP`, `LEVEL`.

| Trường hợp | Server xử lý |
|---|---|
| `pondId` không phải UUID | Đóng với mã `1007` |
| Không gửi `auth` trong 10 giây, bản tin đầu không phải `auth` hoặc `token` rỗng | Đóng với mã `1008` |
| Header `Origin` không nằm trong `WS_ALLOWED_ORIGIN_PATTERNS` | Từ chối bắt tay, HTTP `403` |

## Sự kiện `TelemetryIngested`

Phát lên exchange `aquacare.events`, routing key `device.telemetry.ingested`, đúng schema trong `asyncapi.yaml`:

```json
{
  "eventId": "05f5afec-2c7a-4c51-90a4-7ef82f045459",
  "eventType": "TelemetryIngested",
  "occurredAt": "2026-12-16T11:05:24.597360928Z",
  "correlationId": "05f5afec-2c7a-4c51-90a4-7ef82f045459",
  "pondId": "11111111-1111-4111-8111-111111111111",
  "deviceMac": "A1B2C3D4E5F6",
  "recordedAt": "2026-12-16T11:05:24.589Z",
  "isOfflineSynced": false,
  "readings": { "PH": 7.11, "TDS": 364.0, "TEMP": 27.8, "LEVEL": 80.7 }
}
```

## Khi có lỗi

Dịch vụ chỉ nhận `recordedAt` có năm từ 1970 đến 9999. Khi dữ liệu vi phạm ràng buộc
hoặc PostgreSQL trả về SQLState nhóm 22, dịch vụ bỏ bản tin và ghi cảnh báo kèm MAC.
Lỗi kết nối DB vẫn được chuyển đến Paho để thử lại.

Mỗi client WebSocket có hàng đợi riêng tối đa 64 bản tin. Khi đầy, dịch vụ đóng kết nối
của client đó để các client khác tiếp tục nhận dữ liệu.

| Tình huống | Hành vi |
|---|---|
| Payload sai định dạng (không phải JSON, thiếu `seq`, `recordedAt` sai, `readings` không phải số...) | Bỏ bản tin, ghi cảnh báo kèm MAC. Service vẫn chạy |
| Kênh lạ trong `readings` (ví dụ `DO`) | Bỏ riêng kênh đó, lưu các kênh còn lại, ghi cảnh báo |
| Gửi lại `seq` đã lưu | Không thêm dòng, không đẩy WebSocket, không phát sự kiện |
| Mất kết nối Mosquitto | Paho tự kết nối lại, chờ tối đa 5 giây giữa các lần thử. Phiên MQTT được giữ (`cleanSession=false`), nên bản tin đến trong lúc mất kết nối được gửi bù |
| DB lỗi | Không xác nhận bản tin với broker. Broker gửi lại cho tới khi DB lên lại, nên không mất số đo |
| RabbitMQ lỗi | Số đo vẫn được lưu và đẩy WebSocket. Sự kiện được gửi trên luồng riêng nên không làm chậm việc nhận; sự kiện phát lúc RabbitMQ lỗi bị **mất** và ghi log lỗi. RabbitMQ lên lại thì phát tiếp bình thường |

## Kiểm thử nghiệm thu OOP-7 ngày 19/12/2026

Môi trường local dùng JDK 21, khung OOP-4 trên `sprint-1` (`51918d9`), PostgreSQL 17 với
migration V1 của OOP-3, Mosquitto 2.0.20 và RabbitMQ 3.13. Chạy riêng các container thử nghiệm.
Broker dùng ACL của OOP-6 (`24c3c85`), tài khoản đọc `svc-iot-device` và tài khoản gửi theo MAC.
Khi dùng broker này, đặt `MQTT_USERNAME=svc-iot-device` cho dịch vụ. Mẫu ở gốc repo dùng
`aquacare_iot` cho broker hạ tầng chung. Mật khẩu bo mạch và dịch vụ được đặt riêng.

1. Mở WebSocket trực tiếp đến dịch vụ với ID ao đầu tiên ở trên, gửi auth. Tạo queue tạm
   bind vào `aquacare.events` theo `device.telemetry.ingested` trước khi chạy giả lập.
2. Từ thư mục OOP-6, đặt `MQTT_PASSWORD` cho bo mạch rồi chạy
   `python tools/node-simulator/simulator.py --mac A1B2C3D4E5F6 --count 50 --interval 0.1`
   với cổng MQTT phù hợp và dải seq chưa dùng.
3. Lấy thời điểm nhận mỗi frame trừ `recordedAt` do giả lập tạo trên cùng máy trước khi gửi.
   Sắp tăng dần, lấy mẫu thứ 48 trong 50. Kết quả p95 **69,9 ms**, lớn nhất **250,5 ms**.
   Nhận đủ 50 frame, 50 sự kiện và 200 dòng đúng ao, MAC, kênh, giá trị, thời gian và khóa.
   Phép đo kết thúc ở client WebSocket, chưa tính Kong hoặc thời gian trình duyệt vẽ giao diện.
4. Trong lượt kiểm thử lỗi riêng, gửi lại cùng seq, JSON hỏng và seq kiểu chuỗi.
   Không có dòng trùng, log cảnh báo chứa MAC, bản tin hợp lệ tiếp theo vẫn được xử lý.
   Sau khi khởi động lại từng broker, dịch vụ nhận MQTT và phát RabbitMQ trở lại mà không cần
   khởi động lại dịch vụ. Sự kiện gửi lúc RabbitMQ dừng không được phát bù.

Khi ghép OOP-9 (`023e0cd`), dùng ID ao đã ánh xạ ở trên với kết nối thật.
Chế độ mock của web dùng ID riêng `00000000-0000-4000-8000-000000000001`.

## Giới hạn hiện tại

- Mới kiểm tra `token` có giá trị, **chưa kiểm chữ ký JWT và quyền sở hữu ao**. Cần bổ sung khi svc-identity phát hành JWT.
- Sự kiện chưa đi qua Transactional Outbox, vì chưa có bảng `outbox_events`.
- Định dạng bản tin WebSocket ở trên chưa có trong `contracts/`. Web (OOP-9) cần dùng đúng định dạng này.
