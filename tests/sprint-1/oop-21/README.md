# Kiểm thử thủ công OOP-21

Kiểm tra luồng MQTT → PostgreSQL → WebSocket và sự kiện RabbitMQ của `svc-iot-device`. Lượt `RUN-20261220-01` dùng commit `6619d2b915bac59e3bb5c787965adf0ed468d40e4b2cb76dfb4658e240f394a1` của [PR #23](https://github.com/ngnsusinn/aquacare-oosd/pull/23).

## Chuẩn bị

1. Checkout build vào thư mục riêng. Chạy PostgreSQL 17, Mosquitto 2.0.20 và RabbitMQ 3.13 trong một project Compose dành riêng cho lượt kiểm thử. Chỉ mở cổng trên loopback. Với PostgreSQL, tạo role `svc_iot_device` có quyền đăng nhập, tạo schema `iot_device_schema` và áp dụng `services/svc-iot-device/src/main/resources/db/migration/V1__create_telemetry_logs.sql` bằng tài khoản quản trị của CSDL thử nghiệm. Lượt này ánh xạ cổng PostgreSQL sang `15432` vì `5432` đã có dịch vụ khác sử dụng.
2. Dùng cấu hình broker và ACL thử nghiệm trong `deploy/mosquitto/` từ repo triển khai. Mosquitto dùng cổng `1883`. RabbitMQ dùng cổng `5672` và Management API dùng cổng `15672`. Tạo exchange kiểu `topic` có tên `aquacare.events` và queue thử nghiệm `oop21-telemetry`. Đặt cả hai ở chế độ durable, bind bằng routing key `device.telemetry.ingested` và kiểm tra binding trước khi gửi MQTT.
3. Dùng JDK 21 và Maven để build, rồi chạy JAR từ gốc repo triển khai. Đặt các biến trong mẫu `.env.example` hoặc export từ một tệp cấu hình riêng. Lượt này đặt `DB_URL=jdbc:postgresql://127.0.0.1:15432/postgres`, `DB_USERNAME=svc_iot_device`, `FLYWAY_ENABLED=false`, `MQTT_URL=tcp://127.0.0.1:1883`, `MQTT_USERNAME=svc-iot-device`, `RABBITMQ_HOST=127.0.0.1`, `SERVER_PORT=8083` và các mật khẩu giả lập tương ứng.

   ```bash
   mvn -B -f services/pom.xml -pl svc-iot-device -am verify -DskipTests
   java -jar services/svc-iot-device/target/svc-iot-device.jar
   ```

4. Xác nhận `curl -i http://127.0.0.1:8083/health/ready` trả HTTP 200 và `UP`. Mở hai client qua `websocat -t ws://127.0.0.1:8083/ws/v1/ponds/<pondId>/live`, dùng các ID `11111111-1111-4111-8111-111111111111` và `22222222-2222-4222-8222-222222222222`. Gửi `{"type":"auth","token":"oop21-test"}` ngay khi mỗi client kết nối. Ghi frame của hai kết nối vào hai tệp riêng.
5. Đăng nhập MQTT bằng tài khoản giả lập `A1B2C3D4E5F6`. Publish với `mosquitto_pub -q 1` vào `aquacare/nodes/A1B2C3D4E5F6/telemetry`. Ví dụ payload hợp lệ dưới đây. Dùng `seq` mới và đổi `recordedAt` giữa các ca cần phân biệt sự kiện RabbitMQ.

   ```json
   {"seq":210001,"recordedAt":"2026-12-20T02:00:00Z","readings":{"PH":7.2,"TDS":350,"TEMP":28,"LEVEL":80}}
   ```

Lọc `iot_device_schema.telemetry_logs` bằng `idempotency_key LIKE '%:210001:%'`, thay `210001` bằng `seq` cần kiểm tra. Lọc WebSocket theo `seq`. Sự kiện RabbitMQ có thể đối chiếu bằng `deviceMac` và `recordedAt`. Đọc và xác nhận các sự kiện trong queue riêng của lượt chạy để có số đếm đầu ca rõ ràng.

## Chạy từng ca

| Ca | Thao tác và kết quả mong đợi |
|----|-----------------------------|
| `TC-OOP7-01` | Gửi một payload bốn kênh. So MAC, ao, kênh, giá trị và thời gian trong 4 dòng mới. Kiểm tra `ingested_at` có giá trị và `is_offline_synced=false`. Ao ánh xạ nhận 1 frame đúng, ao còn lại nhận 0. |
| `TC-OOP7-02` | Gửi payload mới với `recordedAt` riêng. Đọc 1 sự kiện đúng exchange và routing key. Xác nhận `eventId`, `eventType`, `occurredAt`, `correlationId`, dữ liệu đã lưu và `isOfflineSynced=false`. |
| `TC-OOP7-03` | Dùng Python 3.11 với `tools/node-simulator/requirements.txt`. Chạy `python tools/node-simulator/simulator.py --mac A1B2C3D4E5F6 --count 50 --interval 0.1 --seq-start 210100`. Ghi mốc nhận mỗi frame trên cùng máy, ví dụ qua `jq --unbuffered -c '[now,.]'`. Ghép đủ 50 frame theo MAC và `seq` từ `210100` đến `210149`. Trừ `recordedAt` được tạo ngay trước publish khỏi mốc nhận, sắp tăng và lấy mẫu thứ 48. p95 phải ≤ 1.000 ms. |
| `TC-OOP7-04` | Gửi payload bốn kênh, xác nhận 4 khóa dạng `{mac}:{seq}:{channel_code}`, 1 frame và 1 sự kiện. Gửi lại cùng payload. Số dòng và frame giữ nguyên, queue thêm 0 sự kiện; dịch vụ ghi nhận bỏ bản tin trùng. |
| `TC-OOP7-05A`–`05D` | Lần lượt gửi `{`, payload thiếu `seq`, payload có `seq` là chuỗi, và payload có `recordedAt` là `+10000-01-01T00:00:00Z`. Sau từng lần gửi, xác nhận 0 dòng, 0 frame và 0 sự kiện mới, log chứa MAC. Giữa hai biến thể, gửi payload đối chứng với `seq` mới và kiểm tra tăng 4 dòng, 1 frame và 1 sự kiện. |
| `TC-OOP7-06` | Gửi bản tin đối chứng và ghi PID dịch vụ. Dừng rồi bật lại riêng Mosquitto. Ghi mốc `running` và `SUBSCRIBE` trong log broker. Sau đó gửi một bản tin mới bằng giả lập, kiểm tra 4 dòng, 1 frame và PID giữ nguyên. |
| `TC-OOP7-07` | Gửi bản tin đối chứng rồi dừng riêng RabbitMQ. Gửi payload mới, xác nhận 4 dòng, 1 frame và log lỗi phát. Bật RabbitMQ, kiểm tra binding, gửi một bản tin mới có thời điểm riêng và xác nhận đúng một sự kiện cho bản tin mới, PID giữ nguyên. Ghi riêng sự kiện của bản tin gửi lúc broker dừng. |
| `TC-OOP7-08` | Gửi `readings` gồm `PH` và `DO`. Xác nhận 1 dòng PH, 0 dòng DO, frame và sự kiện chỉ có PH. Log ghi MAC và số kênh bị bỏ. |

Dừng client, JAR và các container/volume riêng của lượt kiểm thử khi hoàn tất.

## Hồ sơ lượt chạy

- [Báo cáo Word](../../../docs/testing/sprint-1/oop-21/REPORT.docx)
- [Kết quả CSV](../../../docs/testing/sprint-1/oop-21/RUN-20261220-01/test-results.csv) và [ảnh, log, dữ liệu đo](../../../docs/testing/sprint-1/oop-21/RUN-20261220-01/)
