# Kiểm thử OOP-47 — xác minh OOP-29 (`svc-iot-device`)

Bộ kiểm thử tự động cho task Jira **OOP-47** kiểm chứng triển khai **OOP-29** (`svc-iot-device`: ánh xạ động MAC sang ao qua RabbitMQ, giám sát heartbeat MQTT, phát hiện thiết bị Offline quá 90 giây qua Transactional Outbox và đẩy `device_status` qua WebSocket).

## Phạm vi bao phủ

- `TC-OOP29-01`: Ánh xạ động `MacBound` và đổi ao không cần khởi động lại service; gỡ cấu hình tĩnh `aquacare.pond-by-mac`.
- `TC-OOP29-02A` / `TC-OOP29-02B`: MAC chưa gắn ao hoặc đã gỡ ao (`MacUnbound`) không tạo bản ghi `telemetry_logs`, không phát `TelemetryIngested`, không đẩy WebSocket telemetry; sau `MacUnbound` đẩy `status = "UNBOUND"`.
- `TC-OOP29-03`: Nhận `MqttHeartbeat` QoS 0, cập nhật `device_runtime_states`, đẩy `device_status = "ONLINE"`, ảnh chụp tức thì cho client kết nối mới và `UNBOUND` cho ao chưa gắn MAC.
- `TC-OOP29-04A` / `TC-OOP29-04B`: Tách riêng kết quả chức năng AC #2 (`04A` — phát hiện Offline quá ngưỡng, ghi đúng 1 sự kiện `DeviceOffline` qua Outbox, phục hồi `ONLINE` và chu kỳ 2 có `eventId` khác) và kết quả đối chiếu ngưỡng thời gian `<= 90 giây` của `NFR-REL-003` (`04B`, đo thực tế với cấu hình mặc định 90s/5s).
- `TC-OOP29-05A` / `05B` / `05C`: Chặn heartbeat trễ/trùng lặp khi `ONLINE` (không gia hạn mốc Offline), chặn gói cũ khi `OFFLINE` (0 nhấp nháy) nhưng cho phép gói khởi động lại (`uptimeSec` nhỏ), và bỏ qua payload sai định dạng kèm cảnh báo log.
- `TC-OOP29-06A` / `06B` / `06C`: Lũy đẳng `processed_events`, đảo thứ tự `MacUnbound(T+5s)` trước `MacBound(T)`, bỏ qua `MacUnbound` lệch `pondId`, và đẩy bản tin lỗi vào DLQ (`svc-iot-device.pond.mac.bound.dlq`, `svc-iot-device.pond.mac.unbound.dlq`).
- `TC-OOP29-07`: Phục hồi Transactional Outbox khi RabbitMQ gián đoạn lúc phát `DeviceOffline` (tăng `retry_count`, ghi `last_error`, tự relay sang `PUBLISHED` khi broker lên lại mà không khởi động lại dịch vụ).
- `TC-OOP29-08`: Cô lập CSDL theo SRS `SW-002` (role `svc_iot_device` chỉ có quyền DML, bị từ chối DDL, `flyway_admin` và `pond_config_schema`) và tuân thủ `contracts/openapi.yaml` (`/health/live`, `/health/ready` trả `200`, đường dẫn REST ngoài hợp đồng trả `404`).
- `TC-OOP29-09`: Tích hợp đầu-cuối từ `svc-pond-config` (OOP-28) qua RabbitMQ sang `svc-iot-device` khi cung cấp `AQUACARE_POND_CONFIG_SRC`.

## Yêu cầu môi trường

- JDK 21, Maven 3.9+
- Docker (để dựng cô lập PostgreSQL 15 + pgvector, Flyway 10, RabbitMQ 3.13, Eclipse Mosquitto 2.0)
- Python 3.11+ cùng các thư viện trong [requirements.txt](requirements.txt)

## Cách chạy cục bộ

1. Checkout mã nguồn cần kiểm chứng vào một thư mục cô lập (hoặc dùng thư mục gốc repo khi nhánh `main` đã đồng bộ code OOP-29):

```bash
git init --object-format=sha256 .qa-src
git -C .qa-src remote add origin https://github.com/ngnsusinn/aquacare-oosd.git
git -C .qa-src fetch --depth 1 origin refs/pull/34/head
git -C .qa-src checkout FETCH_HEAD
mvn -f .qa-src/services/pom.xml -pl svc-iot-device -am verify
```

2. (Tùy chọn cho `TC-OOP29-09`) Checkout và đóng gói `svc-pond-config` của OOP-28:

```bash
git init --object-format=sha256 .qa-pond
git -C .qa-pond remote add origin https://github.com/ngnsusinn/aquacare-oosd.git
git -C .qa-pond fetch --depth 1 origin refs/pull/33/head
git -C .qa-pond checkout FETCH_HEAD
mvn -f .qa-pond/services/pom.xml -pl svc-pond-config -am -DskipTests package
```

3. Cài đặt thư viện Python và chạy bộ kiểm thử:

```bash
python -m pip install -r tests/sprint-2/oop-47/requirements.txt

# Chạy đầy đủ với ngưỡng mặc định 90 giây (khớp cấu hình nghiệm thu OOP-29)
AQUACARE_SRC="$PWD/.qa-src" AQUACARE_POND_CONFIG_SRC="$PWD/.qa-pond" \
  python -m unittest discover -s tests/sprint-2/oop-47 -v

# Hoặc rút ngắn ngưỡng timeout cho lượt kiểm tra nhanh / CI
AQUACARE_SRC="$PWD/.qa-src" AQUACARE_POND_CONFIG_SRC="$PWD/.qa-pond" \
  QA_OFFLINE_TIMEOUT_SEC=10 QA_OFFLINE_CHECK_MS=500 QA_REBOOT_TOLERANCE_SEC=2 \
  python -m unittest discover -s tests/sprint-2/oop-47 -v
```

## Hồ sơ bàn giao

- Báo cáo Word: [REPORT.docx](../../../docs/testing/sprint-2/oop-47/REPORT.docx)
- Nhật ký thực thi và bằng chứng: [RUN-20261225-01](../../../docs/testing/sprint-2/oop-47/RUN-20261225-01/)
- Pipeline CI: [oop29-verification.yml](../../../.github/workflows/oop29-verification.yml)
